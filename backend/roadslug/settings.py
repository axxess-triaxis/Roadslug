import os
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse


BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.environ.get("DJANGO_DEBUG", "true").lower() == "true"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY and not DEBUG:
    raise ValueError("DJANGO_SECRET_KEY must be set when DJANGO_DEBUG is false")
SECRET_KEY = SECRET_KEY or "local-only-roadslug-key"
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        "DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost,10.0.2.2"
    ).split(",")
    if host.strip()
]

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "corsheaders",
    "analysis",
]

# The JSON API is stateless and does not use cookie or session authentication.
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "roadslug.urls"
TEMPLATES = []
WSGI_APPLICATION = "roadslug.wsgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
TIME_ZONE = "UTC"

DATABASE_URL = os.environ.get("DATABASE_URL")
def postgres_database_config(database_url):
    parsed_database_url = urlparse(database_url)
    if parsed_database_url.scheme not in {"postgres", "postgresql"}:
        raise ValueError("DATABASE_URL must use the postgres or postgresql scheme")

    ssl_options = {
        "sslmode",
        "sslrootcert",
        "sslcert",
        "sslkey",
        "sslcrl",
        "sslcrldir",
        "sslpassword",
    }
    query = parse_qs(parsed_database_url.query, keep_blank_values=True)
    unsupported_ssl_options = {
        name for name in query if name.startswith("ssl") and name not in ssl_options
    }
    if unsupported_ssl_options:
        names = ", ".join(sorted(unsupported_ssl_options))
        raise ValueError(f"Unsupported PostgreSQL SSL option(s): {names}")

    options = {}
    for name in ssl_options.intersection(query):
        values = query[name]
        if len(values) != 1 or not values[0]:
            raise ValueError(
                f"DATABASE_URL option {name} must be specified once and non-empty"
            )
        options[name] = values[0]

    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(parsed_database_url.path.lstrip("/")),
        "USER": unquote(parsed_database_url.username or ""),
        "PASSWORD": unquote(parsed_database_url.password or ""),
        "HOST": parsed_database_url.hostname or "",
        "PORT": parsed_database_url.port or 5432,
        "CONN_MAX_AGE": 60,
        "OPTIONS": options,
    }


if DATABASE_URL:
    DATABASES = {"default": postgres_database_config(DATABASE_URL)}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "CORS_ALLOWED_ORIGINS",
        (
            "http://localhost:3000,http://localhost:8080,"
            "http://127.0.0.1:3000,http://127.0.0.1:8080"
            if DEBUG
            else ""
        ),
    ).split(",")
    if origin.strip()
]
