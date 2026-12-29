import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("SECRET_KEY", "django-insecure-change-me-in-production")

DEBUG = os.environ.get("DEBUG", "True") == "True"

if not DEBUG and (not SECRET_KEY or SECRET_KEY.startswith("django-insecure")):
    raise ImproperlyConfigured("Set a private SECRET_KEY in backend/.env")

ALLOWED_HOSTS = os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

CSRF_TRUSTED_ORIGINS = [
    origin for origin in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if origin
]

SESSION_ENGINE = "accounts.sessions"
# Someone who opens a notification weeks later should still be logged in.
SESSION_COOKIE_AGE = 60 * 60 * 24 * 90
# Cookies ignore ports, so the default names would collide with every other Django
# project running on localhost.
SESSION_COOKIE_NAME = "semistranger_sessionid"
CSRF_COOKIE_NAME = "semistranger_csrftoken"

if os.environ.get("BEHIND_TLS_PROXY", "False") == "True":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # third-party
    "channels",
    "rest_framework",
    "corsheaders",
    "drf_spectacular",
    # local
    "accounts",
    "friends",
    "chat",
    "notifications",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "core.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

ASGI_APPLICATION = "core.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "semistranger_db"),
        "USER": os.environ.get("POSTGRES_USER", "postgres"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "postgres"),
        "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }
}

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "accounts.validators.PersonalDataSimilarityValidator",
        "OPTIONS": {"user_attributes": ("username", "display_name")},
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/backend/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ── REST Framework ────────────────────────────────────────────────────────────
REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication"
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # Host Nginx appends the real client address, so only the last entry of
    # X-Forwarded-For can be trusted by the throttles.
    "NUM_PROXIES": 1,
    "DEFAULT_THROTTLE_RATES": {
        "signup_ip": os.environ.get("SIGNUP_IP_RATE", "30/hour"),
        "guest_ip": os.environ.get("GUEST_IP_RATE", "60/hour"),
        "login_ip": os.environ.get("LOGIN_IP_RATE", "200/hour"),
        "login_username": os.environ.get("LOGIN_USERNAME_RATE", "20/hour"),
        "recover_ip": os.environ.get("RECOVER_IP_RATE", "50/hour"),
        "recover_username": os.environ.get("RECOVER_USERNAME_RATE", "10/hour"),
        "friend_request": os.environ.get("FRIEND_REQUEST_RATE", "30/hour"),
        "push_device": os.environ.get("PUSH_DEVICE_RATE", "120/hour"),
    },
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Semi Stranger API",
    "DESCRIPTION": "Accounts and friends. Live chat runs over WebSockets",
    "VERSION": "1.0.0",
}

# ── CORS ──────────────────────────────────────────────────────────────────────
CORS_ALLOWED_ORIGINS = [
    origin for origin in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",") if origin
]
CORS_ALLOW_CREDENTIALS = True

# ── Redis & Channels ──────────────────────────────────────────────────────────
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            # The layer blocks on Redis for 5 seconds at a time. redis-py's own default
            # read timeout is just as short and would kill every quiet socket.
            "hosts": [{"address": REDIS_URL, "socket_timeout": None}],
        },
    },
}

# A database of its own: clearing the cache flushes it, and must not take rooms along.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": os.environ.get("CACHE_REDIS_URL", "redis://localhost:6379/1"),
    }
}

# ── Presence ──────────────────────────────────────────────────────────────────
PRESENCE_TTL_SECONDS = 90
PRESENCE_REFRESH_SECONDS = 30
# Long enough to hide a page refresh from friends.
PRESENCE_OFFLINE_GRACE_SECONDS = 3
# Long enough to glance at another app without going offline.
PRESENCE_AWAY_GRACE_SECONDS = 30

# ── Chat ──────────────────────────────────────────────────────────────────────
CHAT_INVITE_SECONDS = 30
# Someone who gets a notification needs time to notice it. It is also how long the
# next notification about the same friend has to wait.
CHAT_AWAY_INVITE_SECONDS = 600
# People they have not accepted can only cause a notification this often, all together.
CHAT_REQUEST_NOTIFICATION_SECONDS = 60
# How long a request waits in someone's notifications until they come back.
CHAT_REQUEST_SECONDS = 60 * 60 * 24 * 7
# How long someone who comes back still sees what became of their invite.
CHAT_ANSWER_SECONDS = 600
CHAT_MESSAGE_MAX_LENGTH = 500
CHAT_HISTORY_SIZE = 50
CHAT_ROOM_TTL_SECONDS = 900
CHAT_ROOM_REFRESH_SECONDS = 60
# How long a room waits for someone who is not connected.
CHAT_JOIN_GRACE_SECONDS = 30
# The same for someone who first has to open a notification.
CHAT_NOTIFIED_GRACE_SECONDS = 120
CHAT_CLOSED_GRACE_SECONDS = 30
CHAT_LOST_GRACE_SECONDS = 120
CHAT_BACKGROUND_GRACE_SECONDS = 600

# ── Notifications ─────────────────────────────────────────────────────────────
# Where push services can reach whoever runs this site.
PUSH_CONTACT = os.environ.get("PUSH_CONTACT", "https://www.semistrangers.asf.run")
