"""Validação de entrada (um único lugar, usada por criar e atualizar)."""
import re
from datetime import datetime

from config import (
    DATE_FORMAT,
    DEFAULT_PRIORITY,
    DEFAULT_STATUS,
    PASSWORD_MIN_LENGTH,
    PRIORITY_MAX,
    PRIORITY_MIN,
    TITLE_MAX_LENGTH,
    TITLE_MIN_LENGTH,
    VALID_ROLES,
    VALID_STATUSES,
)
from middlewares.error_handler import ValidationError

EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')
COLOR_REGEX = re.compile(r'^#[0-9a-fA-F]{6}$')


def require_json_object(data):
    if not isinstance(data, dict) or not data:
        raise ValidationError('Dados inválidos')
    return data


def parse_int_arg(value, name):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValidationError(f'{name} deve ser um número inteiro')


def validate_email(email):
    if not isinstance(email, str) or not EMAIL_REGEX.match(email):
        raise ValidationError('Email inválido')
    return email


def validate_password(password):
    if not isinstance(password, str) or len(password) < PASSWORD_MIN_LENGTH:
        raise ValidationError(f'Senha deve ter no mínimo {PASSWORD_MIN_LENGTH} caracteres')
    return password


def validate_role(role):
    if role not in VALID_ROLES:
        raise ValidationError('Role inválido')
    return role


# ---------------------------------------------------------------- tasks
def _validate_title(title):
    if not isinstance(title, str):
        raise ValidationError('Título deve ser texto')
    if len(title) < TITLE_MIN_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > TITLE_MAX_LENGTH:
        raise ValidationError('Título muito longo')
    return title


def _validate_status(status):
    if status not in VALID_STATUSES:
        raise ValidationError('Status inválido')
    return status


def _validate_priority(priority):
    if not isinstance(priority, int) or isinstance(priority, bool):
        raise ValidationError('Prioridade inválida')
    if priority < PRIORITY_MIN or priority > PRIORITY_MAX:
        raise ValidationError(f'Prioridade deve ser entre {PRIORITY_MIN} e {PRIORITY_MAX}')
    return priority


def _parse_due_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError):
        raise ValidationError('Formato de data inválido. Use YYYY-MM-DD')


def _normalize_tags(tags):
    if isinstance(tags, list):
        if not all(isinstance(t, str) for t in tags):
            raise ValidationError('Tags inválidas')
        return ','.join(tags)
    if tags is not None and not isinstance(tags, str):
        raise ValidationError('Tags inválidas')
    return tags


def validate_task_payload(data, partial=False):
    """Retorna apenas os campos válidos a gravar. `partial=True` é usado no PUT."""
    require_json_object(data)
    clean = {}

    if partial:
        if 'title' in data:
            clean['title'] = _validate_title(data['title'])
    else:
        if not data.get('title'):
            raise ValidationError('Título é obrigatório')
        clean['title'] = _validate_title(data['title'])

    if partial:
        if 'description' in data:
            clean['description'] = data['description']
        if 'status' in data:
            clean['status'] = _validate_status(data['status'])
        if 'priority' in data:
            clean['priority'] = _validate_priority(data['priority'])
        for key in ('user_id', 'category_id'):
            if key in data:
                clean[key] = data[key]
        if 'due_date' in data:
            clean['due_date'] = _parse_due_date(data['due_date'])
        if 'tags' in data:
            clean['tags'] = _normalize_tags(data['tags'])
    else:
        clean['description'] = data.get('description', '')
        clean['status'] = _validate_status(data.get('status', DEFAULT_STATUS))
        clean['priority'] = _validate_priority(data.get('priority', DEFAULT_PRIORITY))
        clean['user_id'] = data.get('user_id')
        clean['category_id'] = data.get('category_id')
        clean['due_date'] = _parse_due_date(data.get('due_date'))
        if data.get('tags'):
            clean['tags'] = _normalize_tags(data['tags'])
    return clean


# ---------------------------------------------------------------- users
def validate_user_create(data):
    require_json_object(data)
    name, email, password = data.get('name'), data.get('email'), data.get('password')
    if not name:
        raise ValidationError('Nome é obrigatório')
    if not email:
        raise ValidationError('Email é obrigatório')
    if not password:
        raise ValidationError('Senha é obrigatória')
    if not isinstance(name, str):
        raise ValidationError('Nome inválido')
    validate_email(email)
    validate_password(password)
    return {'name': name, 'email': email, 'password': password, 'role': validate_role(data.get('role', 'user'))}


def validate_user_update(data):
    require_json_object(data)
    clean = {}
    if 'name' in data:
        if not isinstance(data['name'], str) or not data['name'].strip():
            raise ValidationError('Nome inválido')
        clean['name'] = data['name']
    if 'email' in data:
        clean['email'] = validate_email(data['email'])
    if 'password' in data:
        clean['password'] = validate_password(data['password'])
    if 'role' in data:
        clean['role'] = validate_role(data['role'])
    if 'active' in data:
        if not isinstance(data['active'], bool):
            raise ValidationError('Campo active deve ser booleano')
        clean['active'] = data['active']
    return clean


# ----------------------------------------------------------- categories
def validate_category_payload(data, partial=False):
    require_json_object(data)
    clean = {}
    if not partial and not data.get('name'):
        raise ValidationError('Nome é obrigatório')
    if 'name' in data:
        if not isinstance(data['name'], str) or not data['name'].strip():
            raise ValidationError('Nome inválido')
        clean['name'] = data['name']
    if 'description' in data:
        clean['description'] = data['description']
    if 'color' in data:
        if not isinstance(data['color'], str) or not COLOR_REGEX.match(data['color']):
            raise ValidationError('Cor inválida. Use o formato #RRGGBB')
        clean['color'] = data['color']
    return clean
