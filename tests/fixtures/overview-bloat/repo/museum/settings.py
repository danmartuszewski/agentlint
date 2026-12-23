import os

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
INSTALLED_APPS = ["django.contrib.contenttypes", "catalogue"]
DATABASES = {"default": {"ENGINE": "django.db.backends.postgresql", "NAME": "museum"}}
ROOT_URLCONF = "museum.urls"
USE_TZ = True
