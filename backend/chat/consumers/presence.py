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

    async def on_open(self) -> bool:
        self.friends = FriendDirectory(self.user)
        self.presence = PresenceService()
        self.invites = InviteService()
        self.rooms = ChatRoomService()

        await self.join_group(Groups.lobby(self.user.pk))
        was_online = await self.presence.is_online(self.user.pk)
        await self.refresh()
        friends = await self.friends.all()
        room = await self.rooms.active_for(self.user.pk)
        await self.send_json(
            {
                "type": "hello",
                "online": await self._online(friends),
                "invites": await self.invites.pending(self.user.pk, friends),
                "room": room
                and {
                    "id": room.id,
                    "friend": room.friendship_id,
                    "elsewhere": room.is_connected(self.user.pk),
                },
            }
        )
        if not was_online:
            last_online = await self.presence.record_last_online(self.user.pk)
            await self._announce(online=True, last_online=last_online, friends=friends)
        return True

    async def on_close(self) -> None:
        await self.presence.disconnect(self.user.pk, self.channel_name)
        last_online = await self.presence.record_last_online(self.user.pk)
        await asyncio.sleep(settings.PRESENCE_OFFLINE_GRACE_SECONDS)
        if not await self.presence.is_online(self.user.pk):
            await self._announce(
                online=False, last_online=last_online, friends=await self.friends.all()
            )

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

    async def _announce(self, online: bool, last_online: str, friends: dict[int, int]) -> None:
        for friendship_id, friend_id in friends.items():
            await self.channel_layer.group_send(
                Groups.lobby(friend_id),
                {
                    "type": "friend.presence",
                    "friend": friendship_id,
                    "online": online,
                    "last_online": last_online,
                },
            )
