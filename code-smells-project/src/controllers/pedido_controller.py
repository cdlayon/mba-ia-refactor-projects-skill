"""Controller de Pedidos e relatório de vendas."""
from flask import jsonify, request

from src.models import pedido_model
from src.services import notificacao_service, pedido_service
from src.validators.validators import validar_pedido, validar_status_pedido


def criar_pedido():
    usuario_id, itens = validar_pedido(request.get_json(silent=True))
    resultado = pedido_service.criar_pedido(usuario_id, itens)
    notificacao_service.pedido_criado(resultado["pedido_id"], usuario_id)
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


def listar_pedidos_usuario(usuario_id):
    return jsonify({"dados": pedido_model.listar_por_usuario(usuario_id), "sucesso": True}), 200


def listar_todos_pedidos():
    return jsonify({"dados": pedido_model.listar_todos(), "sucesso": True}), 200


def atualizar_status_pedido(pedido_id):
    novo_status = validar_status_pedido(request.get_json(silent=True))
    pedido_model.atualizar_status(pedido_id, novo_status)
    notificacao_service.status_pedido_alterado(pedido_id, novo_status)
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200


def relatorio_vendas():
    return jsonify({"dados": pedido_service.relatorio_vendas(), "sucesso": True}), 200
