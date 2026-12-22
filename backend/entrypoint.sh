#!/bin/sh
set -e

python manage.py migrate --noinput

# Host Nginx serves this directory through a bind mount, which starts out empty.
python manage.py collectstatic --noinput

if [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
    python manage.py shell -c "
import os
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(is_superuser=True).exists():
    User.objects.create_superuser(
        os.environ.get('DJANGO_SUPERUSER_USERNAME', 'admin'),
        os.environ['DJANGO_SUPERUSER_PASSWORD'],
    )
    print('Superuser created.')
else:
    print('Superuser already exists, skipping.')
"
else
    echo 'DJANGO_SUPERUSER_PASSWORD unset — skipping superuser creation.'
fi

exec "$@"
