"""Proteção das operações administrativas por token configurado em ambiente."""
import hmac
from functools import wraps

from flask import current_app, request

from src.middlewares.error_handler import AuthError


def require_admin(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        expected = current_app.config.get("ADMIN_TOKEN", "")
        received = request.headers.get("X-Admin-Token", "")
        if not expected or not hmac.compare_digest(received, expected):
            raise AuthError("Acesso negado")
        return view(*args, **kwargs)

    return wrapper
