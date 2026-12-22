import time

from chat.absence import ClosedTab, InBackground, LostConnection
from chat.serializers import (
    BackgroundFrameSerializer,
    MessageFrameSerializer,
    ReactionFrameSerializer,
    SeenFrameSerializer,
)

from .base import FrameHandler


class MessageHandler(FrameHandler):
    type = "message"
    serializer_class = MessageFrameSerializer

    async def handle(self, consumer, id, text, reply_to) -> None:
        sent_at = int(time.time() * 1000)
        message = {
            "id": id,
            "sender": consumer.user.pk,
            "text": text,
            "reply_to": reply_to,
            "sent_at": sent_at,
        }
        outcome = await consumer.rooms.add_message(consumer.room.id, message)
        if outcome == "gone":
            return
        # Partner first: the sender may be gone, and answering them would stop us here.
        # A resent message was already delivered; only its confirmation got lost.
        if outcome == "stored":
            await consumer.tell_partner("chat.message", message=message)
        await consumer.send_json({"type": "ack", "id": id, "sent_at": sent_at})


class TypingHandler(FrameHandler):
    type = "typing"

    async def handle(self, consumer) -> None:
        await consumer.tell_partner("chat.typing")


class SeenHandler(FrameHandler):
    type = "seen"
    serializer_class = SeenFrameSerializer

    async def handle(self, consumer, id) -> None:
        if await consumer.rooms.mark_seen(consumer.room.id, consumer.user.pk, id):
            await consumer.tell_partner("chat.seen", id=id)


class ReactionHandler(FrameHandler):
    """Browsers send the reaction they want to end up with, so a repeat is harmless."""

    type = "reaction"
    serializer_class = ReactionFrameSerializer

    async def handle(self, consumer, id, reaction) -> None:
        if await consumer.rooms.react(consumer.room.id, consumer.user.pk, id, reaction):
            await consumer.tell_partner("chat.reaction", id=id, reaction=reaction)


class BackgroundHandler(FrameHandler):
    type = "background"
    serializer_class = BackgroundFrameSerializer

    async def handle(self, consumer, on) -> None:
        # A closing tab reports that it is leaving and, right after, that it is hidden.
        if on and isinstance(consumer.absence, ClosedTab):
            return
        consumer.absence = InBackground() if on else LostConnection()


class LeavingHandler(FrameHandler):
    type = "leaving"

    async def handle(self, consumer) -> None:
        consumer.absence = ClosedTab()


class EndHandler(FrameHandler):
    type = "end"

    async def handle(self, consumer) -> None:
        await consumer.end_chat("left")
