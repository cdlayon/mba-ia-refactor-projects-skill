"""Controller de usuários e login."""
from flask import jsonify, request

from config import ADMIN_ROLE, DEFAULT_ROLE
from middlewares.auth import ensure_role
from services import user_service


def list_users():
    return jsonify(user_service.list_users()), 200


def get_user(user_id):
    return jsonify(user_service.get_user(user_id)), 200


def create_user():
    payload = request.get_json(silent=True)
    # Cadastro público só cria usuários comuns; atribuir outro papel exige token de admin.
    if isinstance(payload, dict) and payload.get('role', DEFAULT_ROLE) != DEFAULT_ROLE:
        ensure_role(ADMIN_ROLE)
    return jsonify(user_service.create_user(payload)), 201


def update_user(user_id):
    payload = request.get_json(silent=True)
    if isinstance(payload, dict) and 'role' in payload:
        ensure_role(ADMIN_ROLE)
    return jsonify(user_service.update_user(user_id, payload)), 200


def delete_user(user_id):
    ensure_role(ADMIN_ROLE)
    user_service.delete_user(user_id)
    return jsonify({'message': 'Usuário deletado com sucesso'}), 200


def get_user_tasks(user_id):
    return jsonify(user_service.list_user_tasks(user_id)), 200


def login():
    return jsonify(user_service.login(request.get_json(silent=True))), 200
