"""
Django settings for Leningrad Meat Plant Digital Museum
"""
import os
import mimetypes
from pathlib import Path
import environ

BASE_DIR = Path(__file__).resolve().parent.parent
mimetypes.add_type('image/webp', '.webp', True)

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ['localhost', '127.0.0.1']),
)

environ.Env.read_env(BASE_DIR / '.env')

SECRET_KEY = env('SECRET_KEY', default='django-insecure-replace-in-production-with-a-real-secret-key-123456')
DEBUG = env('DEBUG', default=False)
ALLOWED_HOSTS = env('ALLOWED_HOSTS', default=['localhost', '127.0.0.1', '.onrender.com', '*'])
ALLOWED_HOSTS = list(dict.fromkeys([*ALLOWED_HOSTS, 'www.lmk-museum.ru', 'lmk-museum.ru']))

INSTALLED_APPS = [
    # The museum app comes first so its admin templates override Django's.
    'museum.apps.MuseumAdminConfig',
    'museum.apps.MuseumAdminSiteConfig',  # django.contrib.admin with the museum's admin site

    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'django.contrib.sitemaps',

    # Third party
    'imagekit',
    'django_extensions',

    # Museum apps
    'apps.fond',
    'apps.gallery',
    'apps.staff',
    'apps.mapblock',
    'apps.news',
    'apps.about',
    'apps.library',
    'apps.history',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'museum.middleware.TextGZipMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'museum.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'museum.context_processors.museum_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'museum.wsgi.application'

# Database
DATABASE_URL = env('DATABASE_URL', default=None)
if DATABASE_URL:
    import dj_database_url
    DATABASES = {'default': dj_database_url.parse(DATABASE_URL)}
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'ru-ru'
TIME_ZONE = 'Europe/Moscow'
USE_I18N = True
USE_TZ = True

# Static files
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']
# CompressedStaticFilesStorage: serves gzip in prod without needing a manifest file.
# Use CompressedManifestStaticFilesStorage only if collectstatic is always run before start.
STATICFILES_STORAGE = (
    'whitenoise.storage.CompressedStaticFilesStorage'
    if not DEBUG
    else 'django.contrib.staticfiles.storage.StaticFilesStorage'
)

# Media files
if not DEBUG:
    # Render persistent disk absolute path
    MEDIA_ROOT = '/opt/render/project/src/media'
else:
    MEDIA_ROOT = BASE_DIR / 'media'

MEDIA_URL = '/media/'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Admin customization
ADMIN_SITE_HEADER = 'Музей трудовой и воинской славы'
ADMIN_SITE_TITLE = 'Администрирование музея'
ADMIN_INDEX_TITLE = 'Управление музеем'

# ── SECURITY ──────────────────────────────────────────────────
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'SAMEORIGIN'

# ── CACHING ───────────────────────────────────────────────────
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'museum-cache',
        'TIMEOUT': 300,
    }
}

# ── WHITENOISE ────────────────────────────────────────────────
WHITENOISE_MAX_AGE = 31536000  # 1 year for static files
DEFAULT_CHARSET = 'utf-8'

SEO_CANONICAL_SCHEME = 'https'
SEO_CANONICAL_DOMAIN = 'www.lmk-museum.ru'
SEO_CANONICAL_URL = f'{SEO_CANONICAL_SCHEME}://{SEO_CANONICAL_DOMAIN}'
