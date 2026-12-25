import asyncio
import json
import logging

from asgiref.sync import sync_to_async
from channels.db import database_sync_to_async
from django.conf import settings
from py_vapid import Vapid02
from pywebpush import WebPushException, webpush
from requests import RequestException

from .keys import PushKeys
from .models import PushDevice

logger = logging.getLogger(__name__)


class PushSender:
    """Sends one notification to every device of a person."""

    TIMEOUT_SECONDS = 5
    # The owner took the permission back, or our key changed since they gave it.
    GONE_STATUSES = (403, 404, 410)

    def __init__(self, user_id: int):
        self.user_id = user_id

    @database_sync_to_async
    def has_devices(self) -> bool:
        return PushDevice.objects.filter(user=self.user_id).exists()

    async def send(self, payload: dict, seconds: int) -> bool:
        """True once a push service took it. After `seconds` it is no longer delivered."""
        deliver = sync_to_async(self._deliver, thread_sensitive=False)
        devices = await self._devices()
        delivered = await asyncio.gather(
            *(deliver(device, json.dumps(payload), seconds) for device in devices)
        )
        gone = [device.pk for device, outcome in zip(devices, delivered) if outcome is None]
        if gone:
            await self._forget(gone)
        return any(delivered)

    @database_sync_to_async
    def _devices(self) -> list[PushDevice]:
        return list(PushDevice.objects.filter(user=self.user_id))

    @database_sync_to_async
    def _forget(self, device_ids: list[int]) -> None:
        PushDevice.objects.filter(pk__in=device_ids).delete()

    def _deliver(self, device: PushDevice, data: str, seconds: int) -> bool | None:
        """None when the device will never get a notification again."""
        try:
            webpush(
                {
                    "endpoint": device.endpoint.decrypt(),
                    "keys": {
                        "p256dh": device.p256dh.decrypt(),
                        "auth": device.auth.decrypt(),
                    },
                },
                data,
                vapid_private_key=Vapid02(PushKeys.private_key()),
                vapid_claims={"sub": settings.PUSH_CONTACT},
                headers={"Urgency": "high"},
                timeout=self.TIMEOUT_SECONDS,
                ttl=seconds,
            )
        except WebPushException as exc:
            status = getattr(exc.response, "status_code", None)
            logger.warning("Push service refused device %s with status %s", device.pk, status)
            return None if status in self.GONE_STATUSES else False
        except RequestException as exc:
            logger.warning("Push service unreachable: %s", type(exc).__name__)
            return False
        return True
