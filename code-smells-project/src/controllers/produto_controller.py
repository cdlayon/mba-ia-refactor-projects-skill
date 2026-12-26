"""Controller de Produtos: orquestra validação, model e resposta."""
import logging

from flask import jsonify, request

from src.middlewares.error_handler import NotFoundError
from src.models import produto_model
from src.validators.validators import validar_filtros_busca, validar_produto

logger = logging.getLogger(__name__)


def _obter_ou_404(produto_id):
    produto = produto_model.buscar_por_id(produto_id)
    if produto is None:
        raise NotFoundError("Produto não encontrado", extra={"sucesso": False})
    return produto


def listar_produtos():
    produtos = produto_model.listar()
    return jsonify({"dados": produtos, "sucesso": True}), 200


def buscar_produto(id):
    return jsonify({"dados": _obter_ou_404(id), "sucesso": True}), 200


def buscar_produtos():
    resultados = produto_model.buscar(**validar_filtros_busca(request.args))
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200


def criar_produto():
    dados = validar_produto(request.get_json(silent=True))
    produto_id = produto_model.criar(**dados)
    logger.info("Produto criado com ID %s", produto_id)
    return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


def atualizar_produto(id):
    _obter_ou_404(id)
    dados = validar_produto(request.get_json(silent=True))
    produto_model.atualizar(id, **dados)
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


def deletar_produto(id):
    _obter_ou_404(id)
    produto_model.deletar(id)
    logger.info("Produto %s deletado", id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200
