"""Controller de Usuários e autenticação."""
import logging

from flask import jsonify, request

from src.middlewares.error_handler import ConflictError, NotFoundError
from src.models import usuario_model
from src.validators.validators import validar_login, validar_usuario

logger = logging.getLogger(__name__)


def listar_usuarios():
    return jsonify({"dados": usuario_model.listar(), "sucesso": True}), 200


def buscar_usuario(id):
    usuario = usuario_model.buscar_por_id(id)
    if usuario is None:
        raise NotFoundError("Usuário não encontrado")
    return jsonify({"dados": usuario, "sucesso": True}), 200


def criar_usuario():
    dados = validar_usuario(request.get_json(silent=True))
    if usuario_model.existe_email(dados["email"]):
        raise ConflictError("Email já cadastrado")
    usuario_id = usuario_model.criar(**dados)
    logger.info("Usuário criado: id=%s", usuario_id)
    return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201


def login():
    email, senha = validar_login(request.get_json(silent=True))
    usuario = usuario_model.autenticar(email, senha)
    if usuario is None:
        logger.info("Login falhou")
        return jsonify({"erro": "Email ou senha inválidos", "sucesso": False}), 401
    logger.info("Login bem-sucedido: usuário %s", usuario["id"])
    return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200
