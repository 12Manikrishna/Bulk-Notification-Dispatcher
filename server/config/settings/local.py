import os
from .common import *

EMAIL_BACKEND = (
 "django.core.mail.backends.smtp.EmailBackend"
)

EMAIL_HOST = os.getenv(
 "EMAIL_HOST",
 "mailhog",
)

EMAIL_PORT = int(
 os.getenv(
 "EMAIL_PORT",
 "1025",
 )
)

EMAIL_USE_TLS = False
EMAIL_USE_SSL = False

DEFAULT_FROM_EMAIL = os.getenv(
 "DEFAULT_FROM_EMAIL",
 "notifications@example.com",
)

EMAIL_TIMEOUT = 10