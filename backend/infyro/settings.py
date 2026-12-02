"""Django settings for the AI Resume Builder API (Infyro).

All environment-specific values are read from environment variables (see
`.env.example`). Development defaults are safe for local use only.
"""

import os
import sys
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name: str, default: str = "") -> list[str]:
    return [v.strip() for v in os.getenv(name, default).split(",") if v.strip()]


DEBUG = env_bool("DJANGO_DEBUG", False)
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG or "pytest" in sys.modules or env_bool("INFYRO_ALLOW_INSECURE_KEY"):
        SECRET_KEY = "dev-only-insecure-key-change-me"
    else:
        raise RuntimeError("DJANGO_SECRET_KEY must be set when DJANGO_DEBUG is false.")

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "drf_spectacular",
    "apps.core",
    "apps.accounts",
    "apps.resumes",
    "apps.documents",
    "apps.intelligence",
    "apps.workspace",
    "apps.career",
    "apps.governance",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.accounts.middleware.SessionTrackingMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "infyro.urls"
WSGI_APPLICATION = "infyro.wsgi.application"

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
            ]
        },
    }
]

# PostgreSQL is the production database. SQLite is used only when DATABASE_URL
# is not configured (local development / tests).
DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}", conn_max_age=60, conn_health_checks=True
    )
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATIC_ROOT.mkdir(exist_ok=True)  # WhiteNoise warns at startup when the folder is missing

# Private file storage. Files are never served by a public URL; downloads go
# through signed, expiring, owner-checked API links.
PRIVATE_MEDIA_ROOT = Path(os.getenv("PRIVATE_MEDIA_ROOT", BASE_DIR / "private_media"))
_storage_backend = os.getenv("FILE_STORAGE_BACKEND", "") or "django.core.files.storage.FileSystemStorage"
STORAGES = {
    # For S3-compatible object storage set FILE_STORAGE_BACKEND to e.g.
    # storages.backends.s3.S3Storage (django-storages) with a private bucket.
    "default": {
        "BACKEND": _storage_backend,
        "OPTIONS": {"location": str(PRIVATE_MEDIA_ROOT)} if _storage_backend.endswith("FileSystemStorage") else {},
    },
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}
UPLOAD_MAX_BYTES = int(os.getenv("UPLOAD_MAX_BYTES", 5 * 1024 * 1024))
DATA_UPLOAD_MAX_MEMORY_SIZE = UPLOAD_MAX_BYTES + 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = UPLOAD_MAX_BYTES + 1024 * 1024
SIGNED_LINK_TTL_SECONDS = int(os.getenv("SIGNED_LINK_TTL_SECONDS", 300))
GENERATED_FILE_RETENTION_DAYS = int(os.getenv("GENERATED_FILE_RETENTION_DAYS", 30))

# --- Sessions, CSRF and security headers -----------------------------------
SESSION_COOKIE_AGE = int(os.getenv("SESSION_COOKIE_AGE", 60 * 60 * 24 * 14))
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = False  # the SPA reads it to send X-CSRFToken
SECURE_COOKIES = env_bool("SECURE_COOKIES", not DEBUG)
SESSION_COOKIE_SECURE = SECURE_COOKIES
CSRF_COOKIE_SECURE = SECURE_COOKIES
SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", False)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https") if env_bool("BEHIND_TLS_PROXY") else None
SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", 0 if DEBUG else 31536000))
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"

CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
CORS_ALLOW_CREDENTIALS = True

# --- REST framework ---------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["apps.core.common.CsrfEnforcedSessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "apps.core.common.StandardPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_FILTER_BACKENDS": [],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "apps.core.exceptions.api_exception_handler",
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.UserRateThrottle",
        "rest_framework.throttling.AnonRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "user": os.getenv("THROTTLE_USER", "1200/hour"),
        "anon": os.getenv("THROTTLE_ANON", "300/hour"),
        "auth": os.getenv("THROTTLE_AUTH", "20/minute"),
        "ai": os.getenv("THROTTLE_AI", "30/minute"),
        "upload": os.getenv("THROTTLE_UPLOAD", "20/hour"),
    },
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "AI Resume Builder API (Infyro)",
    "DESCRIPTION": "REST API for resumes, analysis, job matching, applications, interview practice and career planning.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
}

# --- Cache (rate limits, quotas) --------------------------------------------
REDIS_URL = os.getenv("REDIS_URL", "")
CACHES = {
    "default": {"BACKEND": "django.core.cache.backends.redis.RedisCache", "LOCATION": REDIS_URL}
    if REDIS_URL
    else {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "infyro"}
}

# --- Background work ---------------------------------------------------------
# Without a broker, tasks run synchronously in the request (eager mode) so the
# app remains fully usable in local development.
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", REDIS_URL)
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "") or None
CELERY_TASK_ALWAYS_EAGER = env_bool("CELERY_TASK_ALWAYS_EAGER", not CELERY_BROKER_URL)
CELERY_TASK_EAGER_PROPAGATES = False
CELERY_TASK_TIME_LIMIT = 120
CELERY_TASK_SOFT_TIME_LIMIT = 100
CELERY_BEAT_SCHEDULE = {
    "dispatch-due-reminders": {"task": "apps.workspace.tasks.dispatch_due_reminders", "schedule": 300.0},
    "purge-expired-files": {"task": "apps.documents.tasks.purge_expired_files", "schedule": 3600.0},
}


# --- In-house ML models (docs/ML.md) -------------------------------------------------------
# Off by default. When on, a model is used only if listed in ML_MODELS ("m1,m2", "gated" =
# every model whose artefact passed its evaluation gate, or "all"), its artefact loads and
# verifies, and the prediction clears its threshold. Otherwise the rule-based code decides.
ML_ENABLED = env_bool("ML_ENABLED", False)
ML_MODELS = os.getenv("ML_MODELS", "gated")
ML_ARTEFACT_DIR = os.getenv("ML_ARTEFACT_DIR", "")
ML_THRESHOLDS = {
    key: float(os.getenv(f"ML_THRESHOLD_{key.upper()}", default))
    for key, default in __import__("ml.config", fromlist=["DEFAULT_THRESHOLDS"]).DEFAULT_THRESHOLDS.items()
}

# --- AI provider ---------------------------------------------------------------
# Writing help comes from the built-in offline assistant. AI_PROVIDER selects a registered provider
# (apps.intelligence.ai.provider.REGISTRY); "offline" is the default and the only one shipped.
AI_PROVIDER = os.getenv("AI_PROVIDER", "offline").strip().lower()
AI_DAILY_REQUEST_LIMIT = int(os.getenv("AI_DAILY_REQUEST_LIMIT", 100))

# --- Speech-to-text for spoken interview answers ------------------------------------------------
# OpenAI's open-source Whisper model, run locally via faster-whisper. Audio never leaves the server and
# is never stored. The first request downloads the model weights once (base.en is ~140 MB).
WHISPER_ENABLED = env_bool("WHISPER_ENABLED", True)
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base.en")  # tiny.en | base.en | small.en | medium.en | small | large-v3 …
WHISPER_LANGUAGE = os.getenv("WHISPER_LANGUAGE", "en")  # "" = auto-detect (needs a multilingual model, e.g. "small")
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")  # cpu | cuda | auto
WHISPER_COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
WHISPER_MODEL_DIR = os.getenv("WHISPER_MODEL_DIR", "")  # where weights are cached; default is the Hugging Face cache
WHISPER_MAX_SECONDS = int(os.getenv("WHISPER_MAX_SECONDS", 300))  # the browser sends 16 kHz mono WAV: ~32 KB per second
WHISPER_MAX_BYTES = WHISPER_MAX_SECONDS * 32000 + 1024 * 1024

# --- Email ---------------------------------------------------------------------
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = os.getenv("EMAIL_HOST", "")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", 587))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "AI Resume Builder <no-reply@localhost>")
PASSWORD_RESET_TIMEOUT = 60 * 60 * 2

# --- Logging: no request bodies or resume content is ever logged ---------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "root": {"handlers": ["console"], "level": os.getenv("LOG_LEVEL", "INFO")},
    "loggers": {"django.request": {"handlers": ["console"], "level": "WARNING", "propagate": False}},
}

SENTRY_DSN = os.getenv("SENTRY_DSN", "")  # monitoring hook, see docs/DEPLOYMENT.md

# Function-based endpoints without a typed response serializer are documented as
# generic JSON objects in the OpenAPI schema; silence the generator's notices so
# `manage.py check --deploy` output stays focused on security findings.
SILENCED_SYSTEM_CHECKS = ["drf_spectacular.W001", "drf_spectacular.W002"]
