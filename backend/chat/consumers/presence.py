import asyncio

from django.conf import settings

from chat.handlers import (
    AcceptHandler,
    CancelHandler,
    DeclineHandler,
    HandlerRegistry,
    InviteHandler,
    PingHandler,
    VisibilityHandler,
)
from chat.services import (
    ChatRoomService,
    FriendDirectory,
    InviteService,
    PresenceService,
)
from core.realtime import Groups

from .base import LiveConsumer


class PresenceConsumer(LiveConsumer):
    """One per open tab: who is online, and invites in both directions."""

    handlers = HandlerRegistry(
        PingHandler,
        InviteHandler,
        AcceptHandler,
        DeclineHandler,
        CancelHandler,
        VisibilityHandler,
    )
    refresh_seconds = settings.PRESENCE_REFRESH_SECONDS
    is_watching = True
    # When they looked away, until friends have been told.
    left_at: str | None = None
    leaving: asyncio.Task | None = None

    async def on_open(self) -> bool:
        self.friends = FriendDirectory(self.user)
        self.presence = PresenceService()
        self.invites = InviteService()
        self.rooms = ChatRoomService()

        self.is_watching = self.scope["query_string"] != b"background=1"

        await self.join_group(Groups.lobby(self.user.pk))
        was_online = await self.presence.is_online(self.user.pk)
        await self.refresh()
        friends = await self.friends.all()
        known = friends | await self.friends.requests()
        room = await self.rooms.active_for(self.user.pk)
        await self.send_json(
            {
                "type": "hello",
                "online": await self._online(friends),
                "invites": await self.invites.pending(self.user.pk, known),
                "answers": await self.invites.answers(self.user.pk, known),
                "room": room
                and {
                    "id": room.id,
                    "friend": room.friendship_id,
                    "elsewhere": room.is_connected(self.user.pk),
                },
            }
        )
        if self.is_watching and not was_online:
            await self._arrive()
        return True

    async def on_close(self) -> None:
        await self.presence.disconnect(self.user.pk, self.channel_name)
        if self.is_watching:
            self.left_at = await self.presence.record_last_online(self.user.pk)
        if self.left_at:
            await self._leave(settings.PRESENCE_OFFLINE_GRACE_SECONDS)

    async def set_watching(self, is_watching: bool) -> None:
        if is_watching == self.is_watching:
            return
        self.is_watching = is_watching
        if self.leaving:
            self.leaving.cancel()
        if not is_watching:
            await self.presence.look_away(self.user.pk, self.channel_name)
            self.left_at = await self.presence.record_last_online(self.user.pk)
            self.leaving = self.start_task(self._leave(settings.PRESENCE_AWAY_GRACE_SECONDS))
            return
        was_online = await self.presence.is_online(self.user.pk)
        await self.refresh()
        self.left_at = None
        if not was_online:
            await self._arrive()

    async def refresh(self) -> None:
        await self.presence.connect(self.user.pk, self.channel_name, self.is_watching)

    async def friend_presence(self, event):
        await self.send_json(
            {
                "type": "presence",
                "friend": event["friend"],
                "online": event["online"],
                "last_online": event["last_online"],
            }
        )

    async def friends_changed(self, event):
        online = await self._online(await self.friends.all())
        await self.send_json({"type": "friends_changed", "online": online})

    async def invite_received(self, event):
        await self.send_json(
            {
                "type": "invite",
                "friend": event["friend"],
                "expires_in": event["expires_in"],
            }
        )

    async def invite_closed(self, event):
        await self.send_json(
            {"type": "invite_closed", "friend": event["friend"], "reason": event["reason"]}
        )

    async def room_opened(self, event):
        await self.send_json(
            {
                "type": "room",
                "id": event["room"],
                "friend": event["friend"],
                "notified": event.get("notified", False),
            }
        )

    async def room_closed(self, event):
        await self.send_json({"type": "room_closed", "id": event["room"]})

    async def _online(self, friends: dict[int, int]) -> list[int]:
        online = await self.presence.online_among(friends.values())
        return [friendship for friendship, friend in friends.items() if friend in online]

    async def _arrive(self) -> None:
        last_online = await self.presence.record_last_online(self.user.pk)
        await self._announce(online=True, last_online=last_online)

    async def _leave(self, grace_seconds: int) -> None:
        await asyncio.sleep(grace_seconds)
        if not await self.presence.is_online(self.user.pk):
            await self._announce(online=False, last_online=self.left_at)
        self.left_at = None

    async def _announce(self, online: bool, last_online: str) -> None:
        for friendship_id, friend_id in (await self.friends.all()).items():
            await self.channel_layer.group_send(
                Groups.lobby(friend_id),
                {
                    "type": "friend.presence",
                    "friend": friendship_id,
                    "online": online,
                    "last_online": last_online,
                },
            )
