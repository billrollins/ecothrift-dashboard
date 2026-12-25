"""
Django settings for ecothrift project — development.
"""
import os
import sys
from decimal import Decimal
from pathlib import Path
from datetime import timedelta
from decouple import Config, Csv, RepositoryEnv, RepositoryEmpty

BASE_DIR = Path(__file__).resolve().parent.parent

# Load `.env` from project root when it exists (local dev); fall back to
# environment variables only (Heroku / production where .env is absent).
_env_path = BASE_DIR / '.env'
if _env_path.is_file():
    config = Config(RepositoryEnv(str(_env_path)))
else:
    config = Config(RepositoryEmpty())


# ── Security ──────────────────────────────────────────────────────────────────
SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)
# development = manifest API dev timelogs under workspace/b-manifest-api/
ENVIRONMENT = config('ENVIRONMENT', default='production')
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=Csv())

# Public storefront hostnames (served by apps.core.middleware.PublicSiteMiddleware).
# Hosts listed here get the public site instead of the staff dashboard SPA. Empty by
# default so local dev and the dashboard host are unaffected; production sets these.
PUBLIC_SITE_HOSTS = config('PUBLIC_SITE_HOSTS', default='', cast=Csv())
# Canonical public host; other public hosts 301-redirect to it (e.g. www → apex).
PUBLIC_SITE_CANONICAL_HOST = config('PUBLIC_SITE_CANONICAL_HOST', default='ecothrift.us')

# ── Web store (public storefront commerce) ────────────────────────────────────
# Payment processor is NOT Stripe (owner decision). The order flow runs end-to-end
# with a no-op "manual" provider (placed → staff arrange payment) until a real
# processor (likely Helcim) is wired — then just set this to its key + add creds.
WEBSTORE_PAYMENT_PROVIDER = config('WEBSTORE_PAYMENT_PROVIDER', default='manual')
# Optional staff address that receives a copy of each new web order.
WEBSTORE_ORDER_NOTIFY_EMAIL = config('WEBSTORE_ORDER_NOTIFY_EMAIL', default='')
# Online Sales public surface (catalog + holds). Staff APIs stay available when false.
ONLINE_SALES_ENABLED = config('ONLINE_SALES_ENABLED', default=False, cast=bool)
# Guest "Ask about this item" without a hold (G2 default — reversible by config).
ONLINE_SALES_INQUIRIES_ENABLED = config('ONLINE_SALES_INQUIRIES_ENABLED', default=True, cast=bool)
# Magic-link customer accounts (G8 guest-first; accounts optional — reversible).
ONLINE_SALES_ACCOUNTS_ENABLED = config('ONLINE_SALES_ACCOUNTS_ENABLED', default=True, cast=bool)
# Deprecated: verified holds now expire by expires_at (3 open days) only.
# Kept for env compatibility; expire_due_reservations no longer uses it.
ONLINE_SALES_REQUEST_TRIAGE_HOURS = config('ONLINE_SALES_REQUEST_TRIAGE_HOURS', default=48, cast=int)
# Deprecated: provisional holds now expire at store close (see provisional_expiry).
ONLINE_SALES_VERIFY_MINUTES = config('ONLINE_SALES_VERIFY_MINUTES', default=30, cast=int)
# Near close-of-business, provisional holds roll to the next open day's close.
ONLINE_SALES_PROVISIONAL_GRACE_MINUTES = config(
    'ONLINE_SALES_PROVISIONAL_GRACE_MINUTES', default=30, cast=int,
)
# Unverified inquiry conversations older than this are deleted.
ONLINE_SALES_INQUIRY_VERIFY_HOURS = config('ONLINE_SALES_INQUIRY_VERIFY_HOURS', default=24, cast=int)

# Microsoft 365 Graph mail. Disabled by default; no credentials are needed locally.
MS_GRAPH_ENABLED = config('MS_GRAPH_ENABLED', default=False, cast=bool)
MS_GRAPH_TENANT_ID = config('MS_GRAPH_TENANT_ID', default='').strip()
MS_GRAPH_CLIENT_ID = config('MS_GRAPH_CLIENT_ID', default='').strip()
MS_GRAPH_CLIENT_SECRET = config('MS_GRAPH_CLIENT_SECRET', default='').strip()
MS_GRAPH_MAILBOX = config('MS_GRAPH_MAILBOX', default='retail@ecothrift.us').strip()
MS_GRAPH_FALLBACK_EMAIL_BACKEND = config(
    'MS_GRAPH_FALLBACK_EMAIL_BACKEND',
    default='django.core.mail.backends.console.EmailBackend',
)

# Existing Django senders route through Graph only when the kill switch is on.
_default_email_backend = (
    'apps.mailbox.backends.GraphEmailBackend'
    if MS_GRAPH_ENABLED
    else 'django.core.mail.backends.console.EmailBackend'
)
EMAIL_BACKEND = config('EMAIL_BACKEND', default=_default_email_backend)
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='Eco-Thrift <retail@ecothrift.us>')
# Online Sales transactional From / Reply-To (G1 — retail@ mailbox).
ONLINE_SALES_EMAIL_FROM = config('ONLINE_SALES_EMAIL_FROM', default='retail@ecothrift.us')
ONLINE_SALES_EMAIL_DISPLAY_NAME = config('ONLINE_SALES_EMAIL_DISPLAY_NAME', default='Eco-Thrift')
ONLINE_SALES_EMAIL_REPLY_TO = config('ONLINE_SALES_EMAIL_REPLY_TO', default='retail@ecothrift.us')
ONLINE_SALES_PUBLIC_BASE_URL = config('ONLINE_SALES_PUBLIC_BASE_URL', default='https://ecothrift.us')
# Host used to build staff password-reset links. Localhost values get http://.
STAFF_DASHBOARD_HOST = config('STAFF_DASHBOARD_HOST', default='dash.ecothrift.us').strip()

# ── Application definition ────────────────────────────────────────────────────
INSTALLED_APPS = [
    # Django built-ins
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.postgres',
    'django.contrib.staticfiles',
    # Third-party
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'django_filters',
    'corsheaders',
    'storages',
    # Project apps
    'apps.accounts',
    'apps.core',
    'apps.hr',
    'apps.inventory',
    'apps.pos',
    'apps.consignment',
    'apps.ai',
    'apps.buying',
    'apps.webstore',
    'apps.mailbox',
    'apps.blog',
    'apps.floorplan',
    'apps.labels',
    'apps.routines',
    'apps.documents',
    'apps.thriftplus',
    'apps.qa',
    'apps.stocktake',
    'apps.hiring',
    'apps.texting',
    'apps.marketing',
    'apps.keys',
    'apps.supplies',
    'apps.signage',  # store signs: list, print PDFs, pins on the store map (#106)
    'apps.storefront',  # the phone site's read-only store feeds (snapshot in memory, gzip, ETag)
    'apps.prep_steps',  # Truck Prep A: Steps (#225; live since v2.340.0, Send is still a dry run)
    'apps.lightbox',  # Light box check-in station, step one: the 100-photo test (#264)
    'apps.projects',  # department projects on the Store tab (#268)
    'apps.retail',  # Retail: Needs attention and AI choose (Retail V2, 2026-12-24)
    'apps.esign',  # shared e-sign app, vendored from {master}/packages/esign (D22); host seam: apps/core/esign_host.py
]

MIDDLEWARE = [
    # Dash row #283: off unless AppSetting core.memory_probe is on; logs the requests that grow a web worker.
    'apps.core.memory_probe.MemoryProbeMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    # Host-based routing: public storefront on public hosts; dashboard on the dash host.
    'apps.core.middleware.PublicSiteMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    # View as (owner 2026-10-21): refuses writes and rolls back reads while the owner views Dash as an employee.
    'apps.accounts.middleware.ViewAsMiddleware',
    'apps.core.middleware.AIUsageActorMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# "Continue with Google" (Thrift+ Join v2, 2026-10-19): Google's sign-in popup hands the sign-in back to the page that
# opened it. Django's default COOP "same-origin" cuts that link, so the popup finished and the page waited forever.
# "same-origin-allow-popups" keeps the protection for everything else (Google's Identity Services docs require it).
SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin-allow-popups'

ROOT_URLCONF = 'ecothrift.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'frontend' / 'dist'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'ecothrift.wsgi.application'

# E-sign (apps/esign, D22): everything Eco-Thrift-specific comes through this one adapter. Links last 14 days, a
# contractor's notice is 14 days, a deleted document is purged after 90 (the package's defaults).
ESIGN_HOST_ADAPTER = 'apps.core.esign_host.EcoThriftHost'
# Where signing links point; blank = https://STAFF_DASHBOARD_HOST. Local runs set the Vite address.
ESIGN_PUBLIC_BASE_URL = config('ESIGN_PUBLIC_BASE_URL', default='').strip()

# ── Database ──────────────────────────────────────────────────────────────────
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DATABASE_NAME', default='local_shared'),
        'USER': config('DATABASE_USER', default='postgres'),
        'PASSWORD': config('DATABASE_PASSWORD', default='password'),
        'HOST': config('DATABASE_HOST', default='localhost'),
        'PORT': config('DATABASE_PORT', default='5432'),
        'OPTIONS': {
            'options': '-c search_path=ecothrift',
        },
    }
    }

# Test DB is created empty; force search_path=public (always present) so django_migrations
# can be created. Covers both ``manage.py test`` and ``pytest`` entry points.
# Dev/prod keep search_path=ecothrift on default above.
_RUNNING_TESTS = (
    (len(sys.argv) >= 2 and sys.argv[1] == 'test')
    or bool(os.environ.get('PYTEST_CURRENT_TEST'))
    or bool(os.environ.get('PYTEST_XDIST_WORKER'))  # a pytest-xdist worker: its argv does not name pytest
    or any('pytest' in (arg or '').lower() for arg in sys.argv[:1])
)
if _RUNNING_TESTS:
    DATABASES['default']['OPTIONS'] = {'options': '-c search_path=public'}
    # Tests only: a fast hasher. The real one (PBKDF2, slow on purpose) made every test sign-in and
    # create_user cost about 0.2 s. Production never takes this branch: apps/core/tests/test_test_only_settings.py.
    PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
    # A worktree keeps its own test database (test_<name>_<worktree folder>): several coders on this PC run tests at
    # the same time with different migrations, and one shared --reuse-db database made their runs collide. The main
    # checkout keeps test_<name>. ECOTHRIFT_TEST_DB names it outright. Created on the first run (all migrations, once).
    _test_db = os.environ.get('ECOTHRIFT_TEST_DB', '').strip()
    if not _test_db and (BASE_DIR / '.git').is_file():  # in a worktree .git is a file, not a folder
        _slug = ''.join(c if c.isalnum() else '_' for c in BASE_DIR.name.lower())[:30].strip('_')
        _test_db = f"test_{DATABASES['default']['NAME']}_{_slug}"
    if _test_db:
        DATABASES['default']['TEST'] = {'NAME': _test_db}
# Read by data migrations that must not depend on a developer's .env during tests.
RUNNING_TESTS = _RUNNING_TESTS

# Dev sign-in (#144): the "As Bill" button on a local sign-in page. Only with DEBUG and never under tests (a test turns
# it on itself); settings_production forces it off. DEV_LOGIN_USER names another active superuser (id, username, email).
DEV_LOGIN_ENABLED = DEBUG and not _RUNNING_TESTS
DEV_LOGIN_USER = config('DEV_LOGIN_USER', default='')

# ── Cache (database backend; release runs createcachetable) ─────────────────────
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
        'LOCATION': 'django_cache_table',
    }
}

# Optional second DB for management commands run locally against production (set PROD_DATABASE_*).
_prod_name = config('PROD_DATABASE_NAME', default='')
if _prod_name:
    DATABASES['production'] = {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': _prod_name,
        'USER': config('PROD_DATABASE_USER', default=config('DATABASE_USER', default='postgres')),
        'PASSWORD': config(
            'PROD_DATABASE_PASSWORD',
            default=config('DATABASE_PASSWORD', default='password'),
        ),
        'HOST': config('PROD_DATABASE_HOST', default=config('DATABASE_HOST', default='localhost')),
        'PORT': config('PROD_DATABASE_PORT', default=config('DATABASE_PORT', default='5432')),
        'OPTIONS': {
            'options': '-c search_path=ecothrift',
        },
    }
    if _RUNNING_TESTS:
        DATABASES['production']['OPTIONS'] = {'options': '-c search_path=public'}

# ── Auth ──────────────────────────────────────────────────────────────────────
AUTH_USER_MODEL = 'accounts.User'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Checklist photos ride in the JSON body as data URLs (2026-10-22: a full-size phone photo went past Django's 2.5 MB
# default and the save failed). The phone shrinks them now; this leaves room for a few.
DATA_UPLOAD_MAX_MEMORY_SIZE = 25 * 1024 * 1024

# ── REST Framework ────────────────────────────────────────────────────────────
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'apps.accounts.authentication.IdleStampJWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_PAGINATION_CLASS': 'ecothrift.pagination.ConfigurablePageSizePagination',
    'PAGE_SIZE': 50,
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'labels_propose_structure': '30/hour',
        'labels_generate_background': '10/hour',
        'auth_login': '30/minute',
        'auth_forgot_password': '10/hour',
        'auth_verify_password': '10/minute',
        'auth_magic_link_ip': '20/hour',
        'auth_magic_link_email': '10/hour',
        'online_hold': '8/minute',
        'online_message': '20/minute',
        # Thrift+ scanner app (apps/thriftplus/public_views.py)
        'thriftplus_login': '20/minute',
        'thriftplus_reset': '10/hour',
        'thriftplus_scan': '240/minute',
        # Screen crash reports (apps/core/views.py app_error_report)
        'app_error_report': '30/hour',
        # Grok intake (apps/buying/intake_views.py): files sent, and reads of what Dash holds
        'grok_intake_write': '120/hour',
        'grok_intake_read': '600/hour',
    },
}

# ── SimpleJWT ─────────────────────────────────────────────────────────────────
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=30),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# ── CORS ──────────────────────────────────────────────────────────────────────
CORS_ALLOWED_ORIGINS = [
    'http://localhost:5173',
    # Allow the local print server management page to call public endpoints
    'http://127.0.0.1:8888',
    'http://localhost:8888',
]
# Bookmarklet on bstock.com POSTs JWT to local runserver (api/buying/token/)
if DEBUG:
    CORS_ALLOWED_ORIGINS = list(CORS_ALLOWED_ORIGINS) + [
        'https://bstock.com',
        'https://www.bstock.com',
    ]
CORS_ALLOW_CREDENTIALS = True

# ── Internationalization ──────────────────────────────────────────────────────
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'America/Chicago'
USE_I18N = True
USE_TZ = True

# ── Static files ──────────────────────────────────────────────────────────────
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

_frontend_dist = BASE_DIR / 'frontend' / 'dist'
STATICFILES_DIRS = []
if (_frontend_dist / 'assets').exists():
    STATICFILES_DIRS.append(_frontend_dist / 'assets')
if _frontend_dist.exists():
    STATICFILES_DIRS.append(_frontend_dist)

# Public storefront build (separate Vite app in frontend-public/, served on the
# public hosts). Its assets are collected under STATIC_ROOT/site and served by
# WhiteNoise at /static/site/* — the public build sets Vite base to match.
_frontend_public_dist = BASE_DIR / 'frontend-public' / 'dist'
if _frontend_public_dist.exists():
    STATICFILES_DIRS.append(('site', _frontend_public_dist))
# index.html served on the public hosts by PublicSiteMiddleware (falls back to the
# holding page when the public build is absent, e.g. local dev).
PUBLIC_SITE_INDEX = (
    str(_frontend_public_dist / 'index.html')
    if (_frontend_public_dist / 'index.html').exists()
    else None
)
# The phone site's phone.html (owner 2026-11-19; same build, its own pass): PublicSiteMiddleware serves it on phones for
# the paths it owns when AppSetting storefront.phone_site is "on" (or the eco_site cookie asks). None = never.
PUBLIC_SITE_PHONE_INDEX = (
    str(_frontend_public_dist / 'phone.html')
    if (_frontend_public_dist / 'phone.html').exists()
    else None
)
# The desktop site's desktop.html (Dash Update #211; same build, its own pass): PublicSiteMiddleware serves it to
# computers (never phones) for the same paths and /scan when AppSetting storefront.desktop_site is "on". None = never.
PUBLIC_SITE_DESKTOP_INDEX = (
    str(_frontend_public_dist / 'desktop.html')
    if (_frontend_public_dist / 'desktop.html').exists()
    else None
)

STORAGES = {
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}

# Serve Vite build output at root paths (e.g. /assets/*) via WhiteNoise so the
# SPA's script/link tags (which use base="/") resolve to real files.
WHITENOISE_ROOT = _frontend_dist if _frontend_dist.exists() else None

# Cache forever the files whose names carry a hash of their content: Vite's (both public builds, under
# /static/site/assets/, e.g. index-i37Vw-z_.js) and Django's manifest copies (name.<12 hex>.ext, which WhiteNoise's own
# test marked immutable before this setting replaced it). Everything else keeps WhiteNoise's short max-age.
WHITENOISE_IMMUTABLE_FILE_TEST = r'^/static/(?:site/assets/.+-[A-Za-z0-9_-]{8}\.[A-Za-z0-9]+|.+\.[0-9a-f]{12}\.[A-Za-z0-9]+)$'

# ── S3 Storage ────────────────────────────────────────────────────────────────
USE_S3 = config('USE_S3', default=False, cast=bool)

if USE_S3:
    STORAGES['default'] = {
        # One boto3 connection per worker, not one per request thread (+12 MB each; Dash row #283, 12-10).
        'BACKEND': 'apps.core.s3_storage.SharedConnectionS3Storage',
    }
    AWS_ACCESS_KEY_ID = config('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = config('AWS_SECRET_ACCESS_KEY')
    AWS_STORAGE_BUCKET_NAME = config('AWS_STORAGE_BUCKET_NAME')
    AWS_S3_REGION_NAME = config('AWS_S3_REGION_NAME', default='us-east-2')
    # Key prefix (house standard D10): dev and prod never share an S3 folder. Local .env sets
    # 'ecothrift/dev'; production leaves it unset (bucket root) until its prefix move.
    AWS_LOCATION = config('AWS_LOCATION', default='')
    AWS_S3_FILE_OVERWRITE = False
    AWS_DEFAULT_ACL = None
    AWS_QUERYSTRING_AUTH = True
else:
    # Local files. STORAGES above replaces Django's own, so 'default' must be named here (it was missing until 12-10).
    STORAGES['default'] = {'BACKEND': 'django.core.files.storage.FileSystemStorage'}
    MEDIA_URL = '/media/'
    MEDIA_ROOT = BASE_DIR / 'media'

# ── AI / LLM — keys and models (single source: .env / Heroku config vars) ───
def _normalize_anthropic_model_id(model_id: str) -> str:
    """Map invalid ids (e.g. claude-haiku-4-6 does not exist; Haiku 4.x is claude-haiku-4-5)."""
    mid = (model_id or '').strip()
    if mid.lower().startswith('grok') or mid.lower().startswith('gemini'):
        return mid
    if mid == 'claude-haiku-4-6':
        return 'claude-haiku-4-5'
    return mid


# --- API keys ---
ANTHROPIC_API_KEY = config('ANTHROPIC_API_KEY', default='').strip()
XAI_API_KEY = (
    config('XAI_API_KEY', default='').strip()
    or config('GROK_API_KEY', default='').strip()
)
XAI_API_BASE = config('XAI_API_BASE', default='https://api.x.ai/v1').strip()
GOOGLE_API_KEY = (
    config('GOOGLE_API_KEY', default='').strip()
    or config('GEMINI_API_KEY', default='').strip()
)
GEMINI_API_KEY = GOOGLE_API_KEY  # alias
# Meta Muse (muse-*): OpenAI-compatible chat completions. Very cheap; used for
# long data-correction runs (product_intelligence).
META_API_KEY = config('META_API_KEY', default='').strip()
META_API_BASE = config('META_API_BASE', default='https://api.meta.ai/v1').strip()
# OpenAI (gpt-* ids): Responses API (Dash #195, #325).
OPENAI_API_KEY = config('OPENAI_API_KEY', default='').strip()
OPENAI_API_BASE = config('OPENAI_API_BASE', default='https://api.openai.com/v1').strip() or 'https://api.openai.com/v1'
# Artificial Analysis data API (Dash #195): model prices, Intelligence Index, speed for Settings > AI. Optional.
ARTIFICIAL_ANALYSIS_API_KEY = config('ARTIFICIAL_ANALYSIS_API_KEY', default='').strip()
# Maps Platform key for POS delivery driving distance (Distance Matrix). Do not reuse Gemini-only keys.
GOOGLE_MAPS_API_KEY = config('GOOGLE_MAPS_API_KEY', default='').strip()

# --- Provider routing (llm_router: auto | anthropic | xai | google | meta) ---
# auto: grok-* → xAI, gemini-* → Google, muse-* → Meta, otherwise Anthropic. All AI call sites
# route through apps/core/services/llm_router.py.
AI_PROVIDER = config('AI_PROVIDER', default='auto').strip().lower()

# --- Models ---
# Per-purpose model + effort live in Settings > AI (core.AiAction / core.AiModel).
# AI_MODEL is only the emergency fallback when a purpose has no model there or the
# database cannot be read. Migration core/0006 copied the old AI_MODEL_<PURPOSE>
# values into Settings > AI; those env vars are no longer read.
AI_MODEL = _normalize_anthropic_model_id(config('AI_MODEL', default='claude-sonnet-4-6'))

# USD per 1M tokens (update when Anthropic changes pricing; restart required).
AI_PRICING = {
    'claude-sonnet-4-6': {
        'input': Decimal('3.00'),
        'output': Decimal('15.00'),
        'cache_write': Decimal('3.75'),
        'cache_read': Decimal('0.30'),
    },
    'claude-opus-4-6': {
        'input': Decimal('5.00'),
        'output': Decimal('25.00'),
        'cache_write': Decimal('6.25'),
        'cache_read': Decimal('0.50'),
    },
    'claude-haiku-4-5': {
        'input': Decimal('1.00'),
        'output': Decimal('5.00'),
        'cache_write': Decimal('1.25'),
        'cache_read': Decimal('0.10'),
    },
    'gemini-3.1-flash-lite': {
        'input': Decimal('0.25'),
        'output': Decimal('1.50'),
        'cache_write': Decimal('0.00'),
        'cache_read': Decimal('0.00'),
    },
}

# Dash Updates coder API: a coding session sends this in X-Coder-Token. Blank = only a superuser sign-in works.
DASH_CODER_TOKEN = config('DASH_CODER_TOKEN', default='')

# Grok intake (Dash #321): Grok Bot sends its B-Stock files with this in X-Grok-Token; the request then runs as
# the staff login named here. Blank = intake by token is off (the owner's sign-in still works).
GROK_INTAKE_TOKEN = config('GROK_INTAKE_TOKEN', default='')
GROK_INTAKE_USER = config('GROK_INTAKE_USER', default='grokbot')

# ── Buying / B-Stock (search POST is unauthenticated; other calls need JWT) ─
BSTOCK_AUTH_TOKEN = config('BSTOCK_AUTH_TOKEN', default='')
BUYING_REQUEST_DELAY_SECONDS = config(
    'BUYING_REQUEST_DELAY_SECONDS', default=0.0, cast=float
)
# When True, start fetching the next auction's manifest while post-processing the current one.
MANIFEST_PULL_PREFETCH = config('MANIFEST_PULL_PREFETCH', default=True, cast=bool)
BSTOCK_MAX_RETRIES = config('BSTOCK_MAX_RETRIES', default=3, cast=int)
BSTOCK_SEARCH_MAX_PAGES = config('BSTOCK_SEARCH_MAX_PAGES', default=5000, cast=int)
BUYING_SWEEP_MAX_WORKERS = config('BUYING_SWEEP_MAX_WORKERS', default=8, cast=int)
# SOCKS5 for all outbound B-Stock HTTP in apps.buying.services.scraper (optional; requires PySocks).
BUYING_SOCKS5_PROXY_ENABLED = config(
    'BUYING_SOCKS5_PROXY_ENABLED', default=False, cast=bool
)
BUYING_SOCKS5_PROXY_HOST = config('BUYING_SOCKS5_PROXY_HOST', default='')
BUYING_SOCKS5_PROXY_PORT = config('BUYING_SOCKS5_PROXY_PORT', default='')
BUYING_SOCKS5_PROXY_USER = config('BUYING_SOCKS5_PROXY_USER', default='')
BUYING_SOCKS5_PROXY_PASSWORD = config('BUYING_SOCKS5_PROXY_PASSWORD', default='')
# Optional: resolved IP of the proxy host (nslookup proxy-nl.privateinternetaccess.com). Overrides hostname in proxy URL.
BUYING_SOCKS5_PROXY_IP = config('BUYING_SOCKS5_PROXY_IP', default='')
# True = socks5:// (local DNS). False = socks5h:// (remote DNS at proxy). PIA needs True (socks5h → 0x04).
BUYING_SOCKS5_LOCAL_DNS = config('BUYING_SOCKS5_LOCAL_DNS', default=True, cast=bool)
# Dev: log each B-Stock request SOCKS endpoint (redacted) + periodic egress IP via same proxy
BUYING_SOCKS5_DEV_AUDIT = config('BUYING_SOCKS5_DEV_AUDIT', default=False, cast=bool)
BUYING_SOCKS5_EGRESS_PROBE_SECONDS = config(
    'BUYING_SOCKS5_EGRESS_PROBE_SECONDS', default=45.0, cast=float
)

# B-Stock outbound HTTP audit log (apps.buying.services.scraper → logger buying.scraper).
# Always to the console (on Heroku that is `heroku logs`). Locally also to workspace/logs/bstock_api.log
# (house rule: logs live in workspace/). No file on Heroku: a dyno's disk is wiped on every restart.
_ON_HEROKU = bool(os.environ.get('DYNO'))
_BSTOCK_HANDLERS = {
    'bstock_console': {
        'class': 'logging.StreamHandler',
        'formatter': 'bstock_api',
    },
}
if not _ON_HEROKU:
    _LOGS_DIR = BASE_DIR / 'workspace' / 'logs'
    _LOGS_DIR.mkdir(parents=True, exist_ok=True)
    _BSTOCK_HANDLERS['bstock_file'] = {
        'class': 'logging.handlers.RotatingFileHandler',
        'filename': str(_LOGS_DIR / 'bstock_api.log'),
        'maxBytes': 10 * 1024 * 1024,
        'backupCount': 5,
        'formatter': 'bstock_api',
        'encoding': 'utf-8',
    }

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'bstock_api': {
            'format': '%(asctime)s | %(message)s',
            'datefmt': '%Y-%m-%d %H:%M:%S',
        },
    },
    'handlers': _BSTOCK_HANDLERS,
    'loggers': {
        'buying.scraper': {
            'handlers': list(_BSTOCK_HANDLERS),
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# ── Default primary key ──────────────────────────────────────────────────────
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
