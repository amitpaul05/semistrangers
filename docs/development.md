# Development

Messages live only in Redis, never on disk, and are deleted when the chat ends.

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

## Encrypted fields

Usernames, display names, nicknames and notification addresses stay encrypted in Python too:
`user.display_name` prints encrypted text in the admin, the API, logs and templates. Call
`user.display_name.decrypt()`, or use `DecryptedCharField` in a serializer, only where a person is
meant to read it. Setting a field takes plain text as usual. Use `pg_dump` for backups, because
`dumpdata` refuses these fields.

## Guests

Someone who types a friend's code gets an account without a password (`is_guest`). It lives in that
browser until they save it, so guests have no log out button. `delete_old_guests` deletes them after
90 days away, and chat requests that had no answer for 7 days. It runs whenever `api` starts. On a
server, run it daily as well, with `crontab -e`:

```sh
15 4 * * * cd "/path/to/semistrangers" && docker compose exec -T api python manage.py delete_old_guests
```

## Change the secret key

Usernames, display names and nicknames are encrypted with `SECRET_KEY`. After changing it, nobody
can log in until this command has run. Back up the database first and keep the old key.

```sh
docker compose stop api
# put the new SECRET_KEY in backend/.env
docker compose run --rm --entrypoint python api manage.py rotate_secret_key
docker compose up -d api
```

The command asks for the old key. Everyone is logged out once.

## How it fits together

- `backend/accounts`: login. Each way in (sign up, log in, recover) is a strategy.
- `backend/friends`: friendships, nicknames and blocks. One row per pair.
- `backend/chat`: `PresenceConsumer` is open in every tab, `ChatConsumer` once per chat. Each
  message type is a handler in `chat/handlers/`; rooms are changed only by `ChatRoomService`.
- `frontend/services` talk to the server, `frontend/stores` hold state, `frontend/components`
  draw it.

Icons are from Framework7 Icons (MIT).
