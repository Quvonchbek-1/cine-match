"""CineMatch kino sayti sozlamalari.

Barcha maxfiy qiymatlar muhit o'zgaruvchilaridan (environment variables) olinadi.
Lokal ishlatish uchun loyiha ildizida .env fayl yarating (.env.example ga qarang).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv():
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).lower() in ("1", "true", "yes", "on")


def env_list(name, default=""):
    return [x.strip() for x in os.environ.get(name, default).split(",") if x.strip()]


SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me-in-production")
DEBUG = env_bool("DEBUG", False)

ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")
RENDER_HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if RENDER_HOST:
    ALLOWED_HOSTS.append(RENDER_HOST)

CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")
if RENDER_HOST:
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_HOST}")

# Saytning asosiy manzili (sitemap, canonical va og:url uchun), masalan https://kinosayt.uz
SITE_URL = os.environ.get("SITE_URL", "").rstrip("/")
SITE_NAME = os.environ.get("SITE_NAME", "CineMatch")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "django.contrib.humanize",
    "movies",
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

ROOT_URLCONF = "kinosayt.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "movies.context_processors.site",
            ],
        },
    },
]

WSGI_APPLICATION = "kinosayt.wsgi.application"

# Ma'lumotlar bazasi: DATABASE_URL bo'lsa (Neon / Postgres) shuni, aks holda SQLite.
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip().strip("'\"")
if DATABASE_URL.startswith("psql "):  # Neon'dan "psql '...'" ko'rinishida nusxalangan bo'lsa
    DATABASE_URL = DATABASE_URL[5:].strip().strip("'\"")
if DATABASE_URL:
    import dj_database_url

    DATABASES = {
        # Neon bo'sh turganda ulanishlarni yopadi: har so'rovdan oldin ulanish tekshiriladi
        "default": dj_database_url.parse(DATABASE_URL, conn_max_age=60, conn_health_checks=True,
                                         ssl_require=not DEBUG)
    }
    # Neon "pooler" (PgBouncer) server-side kursorlarni qo'llamaydi
    if "-pooler" in DATABASE_URL:
        DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "uz"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        )
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# YouTube pleyeri (embed) sahifa manzilini (Referer) talab qiladi, aks holda "Xato 153" chiqadi.
# Django standarti "same-origin" boshqa saytlarga Referer yubormaydi.
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "home"

# TMDB (https://www.themoviedb.org) — bepul API kalit yoki "API Read Access Token"
# Nusxalashda tushib qolgan probel/yangi qatorlar va "Bearer " so'zi olib tashlanadi
def _clean_tmdb_key(raw):
    import re

    compact = "".join((raw or "").split())
    token = re.search(r"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+", compact)  # Read Access Token
    if token:
        return token.group(0)
    key = re.search(r"(?<![0-9a-fA-F])[0-9a-fA-F]{32}(?![0-9a-fA-F])", compact)  # qisqa API Key
    if key:
        return key.group(0)
    return compact[6:] if compact.lower().startswith("bearer") else compact


TMDB_API_KEY = _clean_tmdb_key(os.environ.get("TMDB_API_KEY", ""))
# Tavsiflar shu tillar ketma-ketligida qidiriladi: avval o'zbekcha, bo'lmasa ruscha, keyin inglizcha
TMDB_LANGUAGES = env_list("TMDB_LANGUAGES", "uz-UZ,ru-RU,en-US")

# Google Search Console tasdiqlash kodi (meta tag content qiymati)
GOOGLE_SITE_VERIFICATION = os.environ.get("GOOGLE_SITE_VERIFICATION", "")

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    SECURE_CONTENT_TYPE_NOSNIFF = True

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
