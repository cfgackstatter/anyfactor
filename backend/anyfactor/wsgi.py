"""WSGI entrypoint: gunicorn anyfactor.wsgi:app"""

from anyfactor.app import app

__all__ = ["app"]
