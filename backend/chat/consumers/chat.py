import asyncio

from django.conf import settings

from chat.absence import Absence, ClosedTab, LostConnection
from chat.handlers import (
    BackgroundHandler,
    EndHandler,
    HandlerRegistry,
    LeavingHandler,
    MessageHandler,
    PingHandler,
    ReactionHandler,
    SeenHandler,
    TypingHandler,
)
from chat.services import ChatRoomService, FriendDirectory, Room
from core.realtime import Groups

from .base import CloseCode, LiveConsumer


class ChatConsumer(LiveConsumer):
    """One person's side of one chat."""

    handlers = HandlerRegistry(
        PingHandler,
        MessageHandler,
        TypingHandler,
        SeenHandler,
        ReactionHandler,
        BackgroundHandler,
        LeavingHandler,
        EndHandler,
    )
    refresh_seconds = settings.CHAT_ROOM_REFRESH_SECONDS

    async def on_open(self) -> bool:
        self.rooms = ChatRoomService()
        self.absence: Absence = LostConnection()
        self.partner_timer: asyncio.Task | None = None
        self.room: Room | None = None

        room = await self.rooms.get(str(self.scope["url_route"]["kwargs"]["room_id"]))
        if room is None or self.user.pk not in room.member_ids:
            await self.close(CloseCode.ROOM_GONE)
            return False

        await self.join_group(Groups.room(room.id))
        await self.join_group(Groups.friendship(room.friendship_id))
        outcome, previous_channel = await self.rooms.join(room, self.user.pk, self.channel_name)
        still_friends = await FriendDirectory(self.user).friend_id(room.friendship_id)
        if outcome != "joined" or not still_friends:
            await self._finish(room, "disconnected")
            await self.close(CloseCode.ROOM_GONE)
            return False
        if previous_channel:
            await self.channel_layer.send(previous_channel, {"type": "chat.replaced"})

        self.room = await self.rooms.get(room.id)
        if self.room is None:
            await self.close(CloseCode.ROOM_GONE)
            return False
        self.partner_id = self.room.partner_of(self.user.pk)
        await self._send_hello()
        await self.tell_partner("chat.back")
        return True

    async def on_close(self) -> None:
        if self.room is None:
            return
        grace_seconds = self.absence.grace_seconds
        if await self.rooms.leave(self.room, self.user.pk, self.channel_name, grace_seconds):
            await self.tell_partner("chat.away", wait=grace_seconds)

    async def refresh(self) -> None:
        if self.room:
            await self.rooms.touch(self.room.id)

    async def tell_partner(self, event_type: str, **data) -> None:
        await self.channel_layer.group_send(
            Groups.room(self.room.id), {"type": event_type, "from": self.user.pk, **data}
        )

    async def end_chat(self, reason: str) -> None:
        if self.room:
            await self._finish(self.room, reason, ended_by=self.user.pk)

    async def chat_message(self, event):
        if event["from"] == self.user.pk:
            return
        message = event["message"]
        await self.send_json(
            {
                "type": "message",
                "id": message["id"],
                "text": message["text"],
                "reply_to": message["reply_to"],
                "sent_at": message["sent_at"],
            }
        )

    async def chat_typing(self, event):
        await self._relay(event, {"type": "typing"})

    async def chat_seen(self, event):
        await self._relay(event, {"type": "seen", "id": event["id"]})

    async def chat_reaction(self, event):
        await self._relay(
            event, {"type": "reaction", "id": event["id"], "reaction": event["reaction"]}
        )

    async def chat_away(self, event):
        if event["from"] != self.user.pk:
            self._wait_for_partner(event["wait"])
            await self.send_json({"type": "away", "wait": event["wait"]})

    async def chat_back(self, event):
        if event["from"] != self.user.pk:
            self._stop_waiting()
            await self.send_json({"type": "back"})

    async def chat_replaced(self, event):
        self.room = None
        await self.send_json({"type": "replaced"})
        await self.close(CloseCode.REPLACED)

    async def chat_ended(self, event):
        self.room = None
        await self.send_json(
            {
                "type": "ended",
                "reason": event["reason"],
                "mine": event["from"] == self.user.pk,
            }
        )
        await self.close()

    async def friendship_ended(self, event):
        # Both sides hear this together, so whoever closes the room first did not choose to leave.
        if self.room:
            await self._finish(self.room, "left")

    async def session_revoked(self, event):
        self.absence = ClosedTab()
        await super().session_revoked(event)

    async def _relay(self, event: dict, frame: dict) -> None:
        if event["from"] != self.user.pk:
            await self.send_json(frame)

    async def _send_hello(self) -> None:
        wait = self.room.seconds_until_gone(self.partner_id)
        if wait is not None:
            self._wait_for_partner(wait)
        await self.send_json(
            {
                "type": "hello",
                "messages": await self.rooms.messages_for(self.room, self.user.pk),
                "seen": self.room.last_seen_by(self.partner_id),
                "away": wait is not None,
            }
        )

    async def _finish(self, room: Room, reason: str, ended_by: int | None = None) -> None:
        # Several sides can notice the end at once; only the one that deletes announces it.
        if await self.rooms.end(room.id):
            await self.channel_layer.group_send(
                Groups.room(room.id),
                {"type": "chat.ended", "from": ended_by, "reason": reason},
            )
            for member_id in room.member_ids:
                await self.channel_layer.group_send(
                    Groups.lobby(member_id), {"type": "room.closed", "room": room.id}
                )

    def _wait_for_partner(self, seconds: float) -> None:
        self._stop_waiting()
        self.partner_timer = self.start_task(self._end_unless_partner_returns(seconds))

    def _stop_waiting(self) -> None:
        if self.partner_timer:
            self.partner_timer.cancel()
            self.partner_timer = None

    async def _end_unless_partner_returns(self, seconds: float) -> None:
        # Redis holds the real deadline; the sleep only decides when to look again.
        while seconds:
            await asyncio.sleep(seconds)
            room = await self.rooms.get(self.room.id) if self.room else None
            seconds = room and room.seconds_until_gone(self.partner_id)
            if seconds == 0:
                await self._finish(room, "disconnected")
