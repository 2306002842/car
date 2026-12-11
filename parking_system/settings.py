"""智慧停车管理系统 Django 配置"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-4c^xq8$-2l_#6uz9*!&23%l@k5-7ci!y9uzps-*ou96023!*!d'

DEBUG = True

ALLOWED_HOSTS = ['127.0.0.1', 'localhost', '*']

# ====== 应用定义 ======
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'captcha',          # 图片验证码
    'parking',          # 主 App
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'parking.middleware.LoginRequiredMiddleware',  # 登录拦截
]

ROOT_URLCONF = 'parking_system.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'parking' / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'parking.context_processors.site_info',
            ],
        },
    },
]

WSGI_APPLICATION = 'parking_system.wsgi.application'

# ====== 数据库（先用 SQLite，后期切 MySQL 改这里即可）======
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
        # 切 MySQL 示例:
        # 'ENGINE': 'django.db.backends.mysql',
        # 'NAME': 'parking',
        # 'USER': 'root',
        # 'PASSWORD': 'xxx',
        # 'HOST': '127.0.0.1',
        # 'PORT': '3306',
    }
}

# ====== 密码校验（开发期弱化）======
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
     'OPTIONS': {'min_length': 4}},
]

# ====== 国际化与时区 ======
LANGUAGE_CODE = 'zh-hans'
TIME_ZONE = 'Asia/Shanghai'
USE_I18N = True
USE_TZ = False  # 中国标准时间，不使用 UTC

# ====== 静态 & 媒体 ======
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'parking' / 'static']

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ====== 登录相关 ======
LOGIN_URL = '/login/'
LOGIN_REDIRECT_URL = '/dashboard/'
SESSION_COOKIE_AGE = 86400  # 会话 24h

# ====== Captcha 配置 ======
CAPTCHA_IMAGE_SIZE = (120, 42)
CAPTCHA_LENGTH = 4
CAPTCHA_TIMEOUT = 5  # 分钟
CAPTCHA_FONT_SIZE = 28

# ====== 业务配置（计费/阈值集中在这里，不散落视图）======
# 计费规则
BILLING_FREE_MINUTES = 15         # 免费时长
BILLING_FIRST_HOUR_FEE = 5.0      # 首小时单价
BILLING_UNIT_MINUTES = 15         # 计费单位（向上取整粒度）
BILLING_UNIT_FEE = 2.0            # 计费单位单价（每 15 分钟 2 元）
BILLING_DAILY_CAP = 30.0          # 单日封顶

# 车牌识别
PLATE_CONFIDENCE_THRESHOLD = 0.7  # 低置信阈值（低于此值提示人工确认）

# 入场幂等
ENTRY_IDEMPOTENT_SECONDS = 60     # 同车牌 60 秒内重复请求视为幂等

# 默认车场（初始化脚本写入，车场表可配置）
DEFAULT_PARKING_LOT_NAME = '校园停车场'
DEFAULT_PARKING_LOT_CAPACITY = 200
DEFAULT_PARKING_LOT_ADDRESS = '学校东门'
