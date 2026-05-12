from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent
env = environ.Env(
    DJANGO_DEBUG=(bool, False),
    SHOW_AGENT_CONTACT_INFO=(bool, False),
    YGL_ADVANCED_ACCESS=(bool, False),
    YGL_PAGE_SIZE=(int, 100),
    YGL_REQUEST_DELAY_MS=(int, 600),
)
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY", default="dev-only-change-me")
DEBUG = env("DJANGO_DEBUG")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])
CSRF_TRUSTED_ORIGINS = env.list("DJANGO_CSRF_TRUSTED_ORIGINS", default=[])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    "apps.ygl",
    "apps.dashboard",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "listing_insights.middleware.NoIndexMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "listing_insights.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.dashboard.context_processors.feature_flags",
                "apps.dashboard.context_processors.last_sync",
            ],
        },
    }
]
WSGI_APPLICATION = "listing_insights.wsgi.application"
ASGI_APPLICATION = "listing_insights.asgi.application"

DATABASES = {"default": env.db("DATABASE_URL", default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}")}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = env("TIME_ZONE", default="America/New_York")
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "/accounts/login/"
LOGIN_REDIRECT_URL = "/overview/"
LOGOUT_REDIRECT_URL = "/accounts/login/"

REDIS_URL = env("REDIS_URL", default="redis://localhost:6379/0")
CELERY_BROKER_URL = env("CELERY_BROKER_URL", default=REDIS_URL)
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND", default=CELERY_BROKER_URL)

YGL_API_KEY = env("YGL_API_KEY", default="")
YGL_API_URL = env("YGL_API_URL", default="https://www.yougotlistings.com/api/rentals/search.php")
YGL_ADVANCED_ACCESS = env("YGL_ADVANCED_ACCESS")
YGL_PAGE_SIZE = env("YGL_PAGE_SIZE")
YGL_REQUEST_DELAY_MS = env("YGL_REQUEST_DELAY_MS")
YGL_CITY_NEIGHBORHOOD = env(
    "YGL_CITY_NEIGHBORHOOD",
    default="Boston,Cambridge,Somerville,Brookline,Watertown,Medford,Quincy,"
    "Boston:Allston,Boston:Brighton,Boston:Back Bay,Boston:Beacon Hill,"
    "Boston:Fenway,Boston:Jamaica Plain,Boston:South End,Boston:Dorchester,"
    "Boston:Roxbury,Boston:Charlestown,Boston:South Boston,Boston:Mission Hill,"
    "Boston:North End,Boston:West Roxbury,Boston:Roslindale",
)
SHOW_AGENT_CONTACT_INFO = env("SHOW_AGENT_CONTACT_INFO")
