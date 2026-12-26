"""Autenticação por token assinado (itsdangerous) e controle por papel."""
from functools import wraps

from flask import current_app, request
from itsdangerous import BadSignature, URLSafeTimedSerializer

from config import ADMIN_ROLE
from middlewares.error_handler import ForbiddenError, UnauthorizedError

_SALT = 'task-manager-auth'


def _serializer():
    return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt=_SALT)


def issue_token(user):
    return _serializer().dumps({'id': user.id, 'role': user.role})


def get_claims():
    """Lê o header 'Authorization: Bearer <token>'. Retorna os claims ou None se ausente/inválido."""
    header = request.headers.get('Authorization', '')
    if not header.startswith('Bearer '):
        return None
    try:
        return _serializer().loads(header[len('Bearer '):], max_age=current_app.config['TOKEN_MAX_AGE_SECONDS'])
    except BadSignature:
        return None


def ensure_role(role):
    claims = get_claims()
    if claims is None:
        raise UnauthorizedError('Autenticação necessária')
    if claims.get('role') != role:
        raise ForbiddenError('Acesso negado')
    return claims


def require_role(role):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            ensure_role(role)
            return view(*args, **kwargs)
        return wrapper
    return decorator


def require_admin(view):
    return require_role(ADMIN_ROLE)(view)
