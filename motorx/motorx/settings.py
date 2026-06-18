"""
Django settings for MotorX project.
"""
import pymysql
# Este es el truco nuevo para saltar el error de versión:
pymysql.version_info = (2, 2, 1, "final", 0) 
pymysql.install_as_MySQLdb()

from pathlib import Path
import os
import pymysql

# Configuramos PyMySQL para que Django crea que es mysqlclient
pymysql.install_as_MySQLdb()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-lp%h@y-1b8t8xim)2+p7p(z4lc2m@8pi1a8+j6y7^g31a8vo1z'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = []

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'usuarios',
    'django.contrib.humanize',
    
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# Aquí usamos el nuevo nombre de tu carpeta de configuración
ROOT_URLCONF = 'motorx.urls'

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
            ],
        },
    },
]

WSGI_APPLICATION = 'motorx.wsgi.application'

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'motos',
        'USER': 'root',
        'PASSWORD': '12345',
        'HOST': 'localhost',
        'PORT': '3307', # Asegúrate de que este puerto sea el que muestra tu XAMPP
    }
}

# Fallback a SQLite local si no hay servidor MySQL disponible
if os.environ.get('DJANGO_USE_SQLITE', '') == '1':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Internationalization
LANGUAGE_CODE = 'es-co'
TIME_ZONE = 'America/Bogota'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = 'static/'
STATICFILES_DIRS = [
    BASE_DIR / "static",
]

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# --- PARCHE DEFINITIVO PARA MARIADB 10.4 (XAMPP) ---
from django.db.backends.mysql.base import DatabaseWrapper
from django.db.backends.mysql.operations import DatabaseOperations

# 1. Engañamos con la versión para pasar el check inicial
DatabaseWrapper.get_database_version = lambda self: (11, 0, 0)

# 2. Desactivamos COMPLETAMENTE el soporte de 'RETURNING'
def patched_return_insert_columns(self, fields):
    return "", []

DatabaseOperations.return_insert_columns = patched_return_insert_columns

# 3. Forzamos a que Django crea que no puede retornar filas desde bulk_insert
DatabaseWrapper.features_class.can_return_rows_from_bulk_insert = property(lambda self: False)
DatabaseWrapper.features_class.can_return_columns_from_insert = property(lambda self: False)
# ---------------------------------------------------