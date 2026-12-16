"""WSGI-точка входа (для gunicorn, если понадобится отдельный HTTP-слой)."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "dating.settings")
application = get_wsgi_application()