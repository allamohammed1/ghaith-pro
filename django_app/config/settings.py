import os
import re
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = False
ALLOWED_HOSTS = os.environ.get("ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
INSTALLED_APPS = ["django.contrib.auth", "django.contrib.contenttypes", "rest_framework", "core"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware", "django.middleware.common.CommonMiddleware",
              "config.headers.security_headers"]
ROOT_URLCONF = "config.urls"
AUTH_USER_MODEL = "core.User"
DATABASES = {"default": {"ENGINE": "django.db.backends.postgresql",
    "NAME": os.environ.get("DB_NAME", "ghaith"), "USER": os.environ.get("DB_USER", "ghaith"),
    "PASSWORD": os.environ["DB_PASSWORD"], "HOST": os.environ.get("DB_HOST", "localhost"),
    "PORT": os.environ.get("DB_PORT", "5432")}}
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"}]
REST_FRAMEWORK = {"DEFAULT_AUTHENTICATION_CLASSES": ["core.auth.ExpiringTokenAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    # Trust X-Forwarded-For only when a proxy really sits in front (docker-compose sets 1 for Caddy).
    "NUM_PROXIES": int(os.environ.get("TRUSTED_PROXIES", "0")),
    "DEFAULT_THROTTLE_RATES": {"anon": "20/min", "login_user": "5/min", "password": "5/min", "offer": "5/hour"}}
# Optional comma-separated list. When set, organizations and users must use one of these.
REGIONS = [r.strip().casefold() for r in os.environ.get("REGIONS", "").split(",") if r.strip()]
# Place search is off until the operator opts in (read the provider's usage policy first).
GEOCODER_URL = os.environ.get("GEOCODER_URL", "").strip().rstrip("/")
# The value is copied into the Content-Security-Policy header, so accept a plain https URL only.
if GEOCODER_URL and not re.fullmatch(r"https://[A-Za-z0-9.-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~-]+)*", GEOCODER_URL):
    raise RuntimeError("GEOCODER_URL must be a plain https URL")
# The public server's limit covers all visitors together and browsers cannot enforce that,
# so it needs an explicit statement that this is a low-traffic deployment.
if "nominatim.openstreetmap.org" in GEOCODER_URL.lower() and os.environ.get("GEOCODER_LOW_VOLUME") != "1":
    raise RuntimeError("Public Nominatim: read its usage policy, then set GEOCODER_LOW_VOLUME=1 or use another provider")
# Off by default so existing API clients may keep sending their own category names.
STRICT_CATEGORIES = os.environ.get("STRICT_CATEGORIES") == "1"
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

if len(SECRET_KEY) < 50:
    raise RuntimeError("DJANGO_SECRET_KEY must be at least 50 characters")
# Memory-hard hashing; older PBKDF2 hashes are upgraded at next login.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.ScryptPasswordHasher",
                    "django.contrib.auth.hashers.PBKDF2PasswordHasher"]
# Shared by all workers, so rate limits cannot be bypassed by hitting another process.
CACHES = {"default": {"BACKEND": "django.core.cache.backends.db.DatabaseCache", "LOCATION": "ghaith_cache"}}
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
