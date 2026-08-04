import os
from pathlib import Path
API_PAGE_SIZE = int(os.environ["API_PAGE_SIZE"])
API_MAX_PAGE_SIZE = int(os.environ["API_MAX_PAGE_SIZE"])
import dj_database_url


BASE_DIR = Path(__file__).resolve().parents[2]


def env_bool(name: str) -> bool:
    """Read a required boolean environment variable."""
    return os.environ[name].strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]

DEBUG = env_bool("DJANGO_DEBUG")

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ["DJANGO_ALLOWED_HOSTS"].split(",")
    if host.strip()
]


INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    "rest_framework",
    "django_filters",

    "apps.core.apps.CoreConfig",
]


MIDDLEWARE = [
 "django.middleware.security.SecurityMiddleware",
 "whitenoise.middleware.WhiteNoiseMiddleware",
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
ASGI_APPLICATION = "config.asgi.application"


DATABASES = {
    "default": dj_database_url.parse(
        os.environ["DATABASE_URL"],
        conn_max_age=60,
    )
}


AUTH_PASSWORD_VALIDATORS = []


LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"

USE_I18N = True
USE_TZ = True


STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


REST_FRAMEWORK = {
 "EXCEPTION_HANDLER": (
 "apps.core.exceptions.api_exception_handler"
 ),
 "DEFAULT_FILTER_BACKENDS": [
 "django_filters.rest_framework.DjangoFilterBackend",
 ],
 "DEFAULT_PAGINATION_CLASS": (
 "apps.core.pagination.StandardPagination"
 ),
 "PAGE_SIZE": API_PAGE_SIZE,
}


# ------------------------------------------------------------------
# Celery and Redis
# ------------------------------------------------------------------

CELERY_BROKER_URL = os.environ["CELERY_BROKER_URL"]
CELERY_RESULT_BACKEND = os.environ["CELERY_RESULT_BACKEND"]

CELERY_TASK_TRACK_STARTED = True
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1

CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT = ["json"]


# ------------------------------------------------------------------
# SMTP and MailHog
# ------------------------------------------------------------------

EMAIL_BACKEND = os.environ["EMAIL_BACKEND"]
EMAIL_HOST = os.environ["EMAIL_HOST"]
EMAIL_PORT = int(os.environ["EMAIL_PORT"])
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS")

DEFAULT_FROM_EMAIL = os.environ["DEFAULT_FROM_EMAIL"]


# ------------------------------------------------------------------
# Notification Settings
# ------------------------------------------------------------------

EMAIL_RATE_LIMIT_PER_MINUTE = int(
    os.environ["EMAIL_RATE_LIMIT_PER_MINUTE"]
)

DELIVERY_MAX_ATTEMPTS = int(
    os.environ["DELIVERY_MAX_ATTEMPTS"]
)

DELIVERY_RETRY_DELAY_SECONDS = int(
    os.environ["DELIVERY_RETRY_DELAY_SECONDS"]
)


# ------------------------------------------------------------------
# CSV Import Settings
# ------------------------------------------------------------------

MAX_CSV_UPLOAD_BYTES = int(
    os.environ["MAX_CSV_UPLOAD_BYTES"]
)

CSV_IMPORT_BATCH_SIZE = int(
    os.environ["CSV_IMPORT_BATCH_SIZE"]
)
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
 "default": {
 "BACKEND": (
 "django.core.files.storage.FileSystemStorage"
 ),
 },
 "staticfiles": {
 "BACKEND": (
 "whitenoise.storage.CompressedStaticFilesStorage"
 ),
 },
}