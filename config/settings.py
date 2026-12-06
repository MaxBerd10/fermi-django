"""
Django settings for the FerMI backend.
"""

from datetime import timedelta
from pathlib import Path
import os

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes")


SECRET_KEY = os.environ["SECRET_KEY"]
DEBUG = env_bool("DEBUG", False)
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()]

# The real request chain is browser -> nginx (TLS) -> Node (production-server.mjs,
# plain HTTP) -> Django, so Django itself never sees a direct HTTPS connection.
# Without this, request.is_secure()/build_absolute_uri() would think every
# request is plain HTTP even in production, and SECURE_SSL_REDIRECT below would
# redirect-loop. nginx sets X-Forwarded-Proto, and the Node proxy forwards it
# through unchanged (see streamProxy's safeUpstreamHeaders).
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Same reasoning, for the hostname: Django is never directly internet-facing
# (only reachable from the Node proxy on the same box), so trusting
# X-Forwarded-Host here is safe -- it's set by our own proxy from nginx's
# already-validated Host, not by an untrusted client. Without this,
# build_absolute_uri() would use this process's own bind address
# (127.0.0.1:8000) for every image/document/video URL instead of the real
# public domain (confirmed: fetch() silently drops a manually-set Host
# header, so X-Forwarded-Host is the only header that actually carries this
# through -- see production-server.mjs's streamProxy).
USE_X_FORWARDED_HOST = True

# Stated explicitly (most are Django's defaults) so the policy can be read -- and audited -- right here.
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 60 * 60 * 12  # a Django-admin session lasts a working day, not the default two weeks
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True

# Failed sign-ins are written to the service log (journald) by apps.accounts.views, under this logger, so a
# password-guessing run shows up there. Everything else keeps Django's defaults.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "loggers": {"fermi.security": {"handlers": ["console"], "level": "INFO", "propagate": False}},
}

if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    # 6 months (same value the Node server sends on the pages). Do not add
    # SECURE_HSTS_PRELOAD without reading what that commitment means (it's very
    # hard to undo once submitted).
    SECURE_HSTS_SECONDS = 15552000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "apps.accounts",
    "apps.content",
    "apps.departments",
    "apps.news",
    "apps.faculties",
    "apps.menu",
    "apps.media_lib",
    "apps.documents",
    "apps.schedule",
    "apps.geo",
    "apps.video",
    "apps.admin_api",
    "apps.site_settings",
    "apps.forms",
    "apps.admission_results",
    "apps.telegram_bot",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "config.middleware.DjangoAdminGateMiddleware",
    # Serves collected static files (admin CSS/JS included) directly from
    # Django -- there's no separate static-file server in front of it, so
    # without this the admin at /django-admin/ would render unstyled.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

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

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["DB_NAME"],
        "USER": os.environ["DB_USER"],
        "PASSWORD": os.environ["DB_PASSWORD"],
        "HOST": os.environ["DB_HOST"],
        "PORT": os.environ["DB_PORT"],
    }
}

# Cache — used for page/fragment caching so repeat requests for the same content
# (department pages, menu tree, news lists) don't hit Postgres every time.
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": os.environ["REDIS_URL"],
        # Redis holds only rate-limit counters and small Telegram bot flags. If it is down, the site must keep answering (the limit is
        # simply not applied for that time; the Node server and nginx have their own limits): the failure is logged, not turned into a 500.
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient", "IGNORE_EXCEPTIONS": True},
    }
}
DJANGO_REDIS_LOG_IGNORED_EXCEPTIONS = True

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

# Local disk storage for now (see project notes) — swapping to S3/R2 later only
# needs a DEFAULT_FILE_STORAGE change, not a model/view rewrite, as long as code
# always goes through Django's storage API (FileField, default_storage) rather
# than touching MEDIA_ROOT paths directly.
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "accounts.User"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticatedOrReadOnly"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "EXCEPTION_HANDLER": "config.exception_handler.exception_handler",
    # Same as DRF's defaults, with the JSON parser swapped for one that keeps every Uzbek field sent
    # to /api/v1/admin/ in the Latin alphabet (see apps/admin_api/uz_script.py).
    "DEFAULT_PARSER_CLASSES": [
        "apps.admin_api.uz_script.UzbekLatinJSONParser",
        "rest_framework.parsers.FormParser",
        "rest_framework.parsers.MultiPartParser",
    ],
    # Login/register brute-force protection lives here, in code, rather than in
    # nginx — the exact gap the old site had until today, and the fix stays in
    # sync with the code by construction instead of risking the same "nginx has
    # its own stale copy" drift that silently blocked video playback today.
    "DEFAULT_THROTTLE_RATES": {
        "auth_login": "10/min",
        "auth_register": "5/min",
        "auth_refresh": "20/min",
        # one bucket per public address, and a whole campus can sit behind one: a class told to apply at once must not be refused
        "public_form": "40/min",
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=14),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
}

CORS_ALLOWED_ORIGINS = [o.strip() for o in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",") if o.strip()]

# Django 6.1's native multi-mailer config (django.core.mail.mailers) --
# EMAIL_BACKEND/EMAIL_HOST/etc. are the deprecated single-mailer settings this
# replaces (RemovedInDjango70Warning). Defaults to printing to the console
# (safe for local dev, no SMTP server needed); set EMAIL_HOST in the
# environment to switch the default mailer to real SMTP.
if os.environ.get("EMAIL_HOST"):
    MAILERS = {
        "default": {
            "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
            "OPTIONS": {
                "host": os.environ["EMAIL_HOST"],
                "port": int(os.environ.get("EMAIL_PORT", "587")),
                "username": os.environ.get("EMAIL_HOST_USER", ""),
                "password": os.environ.get("EMAIL_HOST_PASSWORD", ""),
                "use_tls": env_bool("EMAIL_USE_TLS", True),
            },
        },
    }
else:
    MAILERS = {
        "default": {"BACKEND": "django.core.mail.backends.console.EmailBackend"},
    }
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "no-reply@fermi.uz")
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5173")

# Visitor sign-up (POST /api/v1/auth/register) is closed unless explicitly switched on: nothing on the public site
# uses a visitor account, and an open endpoint only collects unverified accounts. Set PUBLIC_REGISTRATION_ENABLED=true
# in /etc/fermi-django.env to open it again.
PUBLIC_REGISTRATION_ENABLED = env_bool("PUBLIC_REGISTRATION_ENABLED", False)

# Django's stock admin (/django-admin/) is closed unless switched on: the site is managed through its own admin panel
# (/admin/), and nobody had signed in to the stock one in the last 30 days (checked 2026-10-11). Set
# DJANGO_ADMIN_ENABLED=true in /etc/fermi-django.env and restart to open it again.
DJANGO_ADMIN_ENABLED = env_bool("DJANGO_ADMIN_ENABLED", False)


# The staff news bot (apps/telegram_bot). Off unless both are set: the token from @BotFather, and a random string
# Telegram sends back in a header with every update so that only Telegram can call the webhook.
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_WEBHOOK_SECRET = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "").strip()
TELEGRAM_SITE_URL = os.environ.get("TELEGRAM_SITE_URL", "https://fermi.uz").rstrip("/")
