class ChatKeys:
    ROOM_PREFIX = "chat:room:"
    ACTIVE_PREFIX = "chat:active:"

    @staticmethod
    def presence(user_id: int) -> str:
        return f"chat:presence:{user_id}"

    @staticmethod
    def watching(user_id: int) -> str:
        return f"chat:watching:{user_id}"

    @staticmethod
    def online(user_id: int) -> str:
        return f"chat:online:{user_id}"

    @staticmethod
    def invite(friendship_id: int, inviter_id: int) -> str:
        return f"chat:invite:{friendship_id}:{inviter_id}"

    @staticmethod
    def answer(friendship_id: int, inviter_id: int) -> str:
        return f"chat:answer:{friendship_id}:{inviter_id}"

    @staticmethod
    def notified(friendship_id: int, inviter_id: int) -> str:
        return f"chat:notified:{friendship_id}:{inviter_id}"

    @staticmethod
    def request_notified(user_id: int) -> str:
        return f"chat:request_notified:{user_id}"

    @classmethod
    def room(cls, room_id: str) -> str:
        return f"{cls.ROOM_PREFIX}{room_id}"

    @classmethod
    def active_room(cls, user_id: int) -> str:
        return f"{cls.ACTIVE_PREFIX}{user_id}"
