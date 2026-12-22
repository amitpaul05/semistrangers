from abc import ABC, abstractmethod

from chat.exceptions import ChatError
from chat.serializers import EmptyFrameSerializer


class FrameHandler(ABC):
    """Strategy for one kind of frame a browser can send."""

    type: str
    serializer_class = EmptyFrameSerializer

    async def run(self, consumer, frame: dict) -> None:
        serializer = self.serializer_class(data=frame)
        if not serializer.is_valid():
            first_error = next(iter(serializer.errors.values()))[0]
            raise ChatError(str(first_error))
        await self.handle(consumer, **serializer.validated_data)

    @abstractmethod
    async def handle(self, consumer, **data) -> None: ...


class PingHandler(FrameHandler):
    type = "ping"

    async def handle(self, consumer) -> None:
        await consumer.send_json({"type": "pong"})


class HandlerRegistry:
    def __init__(self, *handler_classes: type[FrameHandler]):
        self._handlers = {cls.type: cls() for cls in handler_classes}

    def find(self, frame_type) -> FrameHandler | None:
        return self._handlers.get(frame_type) if isinstance(frame_type, str) else None
