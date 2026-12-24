import hashlib

from django.contrib.sessions.backends.db import SessionStore as DatabaseSessionStore
from django.utils import timezone


# Django mixes the class name into the signature of the saved data, so renaming this
# class would log everyone out.
class SessionStore(DatabaseSessionStore):
    """The browser holds the key and the database only its hash."""

    # Django's session table has room for 40 characters.
    HASH_LENGTH = 40

    @classmethod
    def hash_key(cls, session_key: str) -> str:
        return hashlib.sha256(session_key.encode()).hexdigest()[: cls.HASH_LENGTH]

    def exists(self, session_key):
        return super().exists(self.hash_key(session_key))

    async def aexists(self, session_key):
        return await super().aexists(self.hash_key(session_key))

    def create_model_instance(self, data):
        session = super().create_model_instance(data)
        session.session_key = self.hash_key(session.session_key)
        return session

    async def acreate_model_instance(self, data):
        session = await super().acreate_model_instance(data)
        session.session_key = self.hash_key(session.session_key)
        return session

    def delete(self, session_key=None):
        session_key = session_key or self.session_key
        if session_key:
            super().delete(self.hash_key(session_key))

    async def adelete(self, session_key=None):
        session_key = session_key or self.session_key
        if session_key:
            await super().adelete(self.hash_key(session_key))

    def _get_session_from_db(self):
        session = self._saved_sessions().first()
        if session is None:
            self._session_key = None
        return session

    async def _aget_session_from_db(self):
        session = await self._saved_sessions().afirst()
        if session is None:
            self._session_key = None
        return session

    def _saved_sessions(self):
        return self.model.objects.filter(
            session_key=self.hash_key(self.session_key), expire_date__gt=timezone.now()
        )
