import json
import time
import uuid
from dataclasses import dataclass

from django.conf import settings

from chat.exceptions import ChatError
from chat.redis import ChatKeys, RedisConnection, RoomScripts

from .invites import InviteService


@dataclass(frozen=True)
class Room:
    id: str
    friendship_id: int
    member_ids: tuple[int, int]
    fields: dict

    @classmethod
    def from_hash(cls, room_id: str, fields: dict) -> "Room":
        return cls(
            id=room_id,
            friendship_id=int(fields["friendship"]),
            member_ids=(int(fields["first"]), int(fields["second"])),
            fields=fields,
        )

    def partner_of(self, user_id: int) -> int:
        first, second = self.member_ids
        return second if user_id == first else first

    def is_connected(self, user_id: int) -> bool:
        return f"channel:{user_id}" in self.fields

    def seconds_until_gone(self, user_id: int) -> float | None:
        """None while connected, otherwise how long the room still waits for them."""
        deadline = self.fields.get(f"away:{user_id}")
        return None if deadline is None else max(0.0, float(deadline) - time.time())

    def last_seen_by(self, user_id: int) -> str | None:
        return self.fields.get(f"seen:{user_id}")


class ChatRoomService:
    """The only code that touches rooms. They exist in Redis and nowhere else."""

    EXPIRED_MESSAGE = "That invite has expired."
    BUSY_MESSAGE = "One of you is already in a chat."

    def __init__(self):
        self.redis = RedisConnection.get()

    async def open(
        self, friendship_id: int, inviter_id: int, guest_id: int, inviter_wait: int
    ) -> tuple[str, str]:
        """Turn an invite into a room and return its id and the inviter's tab."""
        room_id = str(uuid.uuid4())
        now = time.time()
        outcome, invite = await self.redis.eval(
            RoomScripts.OPEN,
            4,
            ChatKeys.room(room_id),
            ChatKeys.invite(friendship_id, inviter_id),
            ChatKeys.active_room(inviter_id),
            ChatKeys.active_room(guest_id),
            room_id,
            settings.CHAT_ROOM_TTL_SECONDS,
            friendship_id,
            inviter_id,
            guest_id,
            now + inviter_wait,
            now + settings.CHAT_JOIN_GRACE_SECONDS,
        )
        if outcome == "expired":
            raise ChatError(self.EXPIRED_MESSAGE)
        if outcome == "busy":
            raise ChatError(self.BUSY_MESSAGE)
        return room_id, InviteService.channel_of(invite)

    async def get(self, room_id: str) -> Room | None:
        fields = await self.redis.hgetall(ChatKeys.room(room_id))
        return Room.from_hash(room_id, fields) if fields else None

    async def active_for(self, user_id: int) -> Room | None:
        room_id = await self.redis.get(ChatKeys.active_room(user_id))
        return await self.get(room_id) if room_id else None

    async def join(self, room: Room, user_id: int, channel: str) -> tuple[str, str]:
        """Returns "joined", "gone" or "overdue", and the tab this one replaces."""
        return await self._run(
            RoomScripts.JOIN,
            room.id,
            user_id,
            room.partner_of(user_id),
            channel,
            time.time(),
            settings.CHAT_ROOM_TTL_SECONDS,
        )

    async def leave(self, room: Room, user_id: int, channel: str, grace_seconds: int) -> bool:
        """False when another tab has already taken over this person's place."""
        now = time.time()
        return bool(
            await self._run(
                RoomScripts.LEAVE,
                room.id,
                user_id,
                room.partner_of(user_id),
                channel,
                now,
                now + grace_seconds,
            )
        )

    async def add_message(self, room_id: str, message: dict) -> str:
        """Returns "stored", "duplicate" for a resent message, or "gone"."""
        return await self._run(
            RoomScripts.APPEND,
            room_id,
            message["id"],
            json.dumps(message),
            settings.CHAT_HISTORY_SIZE,
            settings.CHAT_ROOM_TTL_SECONDS,
        )

    async def react(self, room_id: str, user_id: int, message_id: str, reaction: str) -> bool:
        return bool(
            await self._run(
                RoomScripts.REACT,
                room_id,
                message_id,
                user_id,
                reaction,
                settings.CHAT_ROOM_TTL_SECONDS,
            )
        )

    async def mark_seen(self, room_id: str, user_id: int, message_id: str) -> bool:
        return bool(await self._run(RoomScripts.SEEN, room_id, message_id, user_id))

    async def messages_for(self, room: Room, user_id: int) -> list[dict]:
        key = ChatKeys.room(room.id)
        async with self.redis.pipeline() as pipe:
            pipe.lrange(f"{key}:order", 0, -1)
            pipe.hgetall(f"{key}:messages")
            pipe.hgetall(f"{key}:reactions")
            order, messages, reactions = await pipe.execute()

        partner_id = room.partner_of(user_id)
        history = []
        for message_id in order:
            message = json.loads(messages[message_id])
            history.append(
                {
                    "id": message_id,
                    "mine": message["sender"] == user_id,
                    "text": message["text"],
                    "reply_to": message["reply_to"],
                    "sent_at": message["sent_at"],
                    "my_reaction": reactions.get(f"{message_id}:{user_id}", ""),
                    "their_reaction": reactions.get(f"{message_id}:{partner_id}", ""),
                }
            )
        return history

    async def touch(self, room_id: str) -> None:
        await self._run(RoomScripts.TOUCH, room_id, settings.CHAT_ROOM_TTL_SECONDS)

    async def end(self, room_id: str) -> bool:
        """Delete the room and every message in it. False when it was already gone."""
        return bool(await self._run(RoomScripts.END, room_id, room_id))

    async def _run(self, script: str, room_id: str, *arguments):
        return await self.redis.eval(script, 1, ChatKeys.room(room_id), *arguments)
