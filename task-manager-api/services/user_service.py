"""Regras de negócio de usuários e login (sem HTTP)."""
import logging

from sqlalchemy import func

from database import db
from middlewares.auth import issue_token
from middlewares.error_handler import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)
from models.task import Task
from models.user import User
from utils.validators import require_json_object, validate_user_create, validate_user_update

logger = logging.getLogger(__name__)


def get_user_or_404(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        raise NotFoundError('Usuário não encontrado')
    return user


def _email_taken(email, ignore_user_id=None):
    existing = db.session.scalar(db.select(User).where(User.email == email))
    return existing is not None and existing.id != ignore_user_id


def list_users():
    counts = dict(db.session.execute(db.select(Task.user_id, func.count()).group_by(Task.user_id)).all())
    users = db.session.scalars(db.select(User).order_by(User.id))
    return [{**u.to_dict(), 'task_count': counts.get(u.id, 0)} for u in users]


def get_user(user_id):
    user = get_user_or_404(user_id)
    data = user.to_dict()
    data['tasks'] = [t.to_dict() for t in user.tasks]
    return data


def create_user(payload):
    fields = validate_user_create(payload)
    if _email_taken(fields['email']):
        raise ConflictError('Email já cadastrado')
    user = User(name=fields['name'], email=fields['email'], role=fields['role'])
    user.set_password(fields['password'])
    db.session.add(user)
    db.session.commit()
    logger.info('Usuário criado: %s - %s', user.id, user.name)
    return user.to_dict()


def update_user(user_id, payload):
    user = get_user_or_404(user_id)
    fields = validate_user_update(payload)
    if 'email' in fields and _email_taken(fields['email'], ignore_user_id=user.id):
        raise ConflictError('Email já cadastrado')
    password = fields.pop('password', None)
    for key, value in fields.items():
        setattr(user, key, value)
    if password is not None:
        user.set_password(password)
    db.session.commit()
    return user.to_dict()


def delete_user(user_id):
    user = get_user_or_404(user_id)
    db.session.delete(user)  # cascade declarada no model remove as tasks do usuário
    db.session.commit()
    logger.info('Usuário deletado: %s', user_id)


def list_user_tasks(user_id):
    user = get_user_or_404(user_id)
    return [t.to_summary_dict() for t in user.tasks]


def login(payload):
    data = require_json_object(payload)
    email, password = data.get('email'), data.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')

    user = db.session.scalar(db.select(User).where(User.email == email))
    if user is None or not user.check_password(password):
        raise UnauthorizedError('Credenciais inválidas')
    if not user.active:
        raise ForbiddenError('Usuário inativo')

    db.session.commit()  # persiste a migração de hash legado, se houve
    return {
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': issue_token(user),
    }
