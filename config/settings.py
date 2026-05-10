"""
MoneyFit - Django Settings (Railway-ready)
"""
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

# === .env 파일 자동 로드 (로컬 개발용) ===
_env_file = BASE_DIR / ".env"
if _env_file.exists():
    with open(_env_file, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and value and key not in os.environ:
                    os.environ[key] = value

# === 보안 설정 ===
# 운영 환경(Railway)에서는 환경변수에서 받음
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-dev-only-CHANGE-IN-PRODUCTION-with-DJANGO_SECRET_KEY-env-var"
)
DEBUG = os.environ.get("DEBUG", "True").lower() == "true"

# Railway 도메인 자동 허용
ALLOWED_HOSTS = ["*"]
CSRF_TRUSTED_ORIGINS = [
    "https://*.up.railway.app",
    "https://*.railway.app",
]
# 사용자 커스텀 도메인이 있다면 환경변수로 추가
_custom_origin = os.environ.get("CSRF_TRUSTED_ORIGIN", "").strip()
if _custom_origin:
    CSRF_TRUSTED_ORIGINS.append(_custom_origin)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "core",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # ⭐ Railway 정적 파일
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
        "DIRS": [BASE_DIR / "templates"],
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
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

LANGUAGE_CODE = "ko-kr"
TIME_ZONE = "Asia/Seoul"
USE_I18N = True
USE_TZ = True

# === 정적 파일 (Whitenoise + Railway) ===
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# === MoneyFit 설정 ===
# Railway: 환경변수에서 직접 / 로컬: .env 파일에서 로드
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "").strip()

# 모델 선택 (비용·속도 고려)
CLAUDE_MODEL_MAIN = os.environ.get("CLAUDE_MODEL_MAIN", "claude-sonnet-4-6")
CLAUDE_MODEL_FAST = os.environ.get("CLAUDE_MODEL_FAST", "claude-haiku-4-5-20251001")
CLAUDE_MODEL = CLAUDE_MODEL_MAIN

# Claude API 키가 없으면 모든 AI 기능 사용 불가
# (서버는 시작되지만, AI 페이지 접근 시 에러 페이지 표시)
AI_AVAILABLE = bool(ANTHROPIC_API_KEY)

# 시연용 고정 사용자 ID
DEMO_USER_ID = 1

# === HTTPS 보안 (운영 전용) ===
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
