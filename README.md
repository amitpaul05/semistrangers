# Semi Strangers

A private chat for two people who met once in an anonymous chat. They log in, add each other
by code, see when the other one is online, and talk while both are there. Messages live only
in Redis, never on disk, and are deleted when the chat ends.

## Run it locally

```sh
cp backend/.env.example backend/.env
docker compose up -d --build
```

| What | Where |
| --- | --- |
| App | http://localhost:3009 |
| Admin | http://localhost:8009/backend/admin/ |
| API docs | http://localhost:8009/backend/api/docs/ |

For frontend work with hot reload, stop the `web` container and run `npm run dev -- -p 3009`
in `frontend/` with `NEXT_PUBLIC_API_URL=http://localhost:8009` in `.env.local`.

## Tests

```sh
docker compose exec api pytest
```

## After changing a model

```sh
docker compose up -d --build api
docker compose exec api python manage.py makemigrations
docker compose cp api:/app/<app>/migrations/. backend/<app>/migrations/
```

## Go live

1. In `backend/.env` set a new `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS=yourdomain.com`,
   `CSRF_TRUSTED_ORIGINS=https://yourdomain.com`, `CORS_ALLOWED_ORIGINS=` (empty),
   `BEHIND_TLS_PROXY=True`, and new database and superuser passwords.
2. Create `.env` next to `docker-compose.yaml` with `NEXT_PUBLIC_API_URL=` (empty).
3. `docker compose up -d --build`

## How it fits together

- `backend/accounts`: login. Each way in (sign up, log in, recover) is a strategy.
- `backend/friends`: friendships, nicknames and blocks. One row per pair.
- `backend/chat`: `PresenceConsumer` is open in every tab, `ChatConsumer` once per chat. Each
  message type is a handler in `chat/handlers/`; rooms are changed only by `ChatRoomService`.
- `frontend/services` talk to the server, `frontend/stores` hold state, `frontend/components`
  draw it.

Icons are from Framework7 Icons (MIT).
