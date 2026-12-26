"""Regras de negócio de pedidos e relatório de vendas."""
from src.config.settings import DESCONTO_FAIXAS
from src.middlewares.error_handler import NotFoundError, ValidationError
from src.models import pedido_model, produto_model, usuario_model


def criar_pedido(usuario_id, itens):
    if usuario_model.buscar_por_id(usuario_id) is None:
        raise NotFoundError("Usuário não encontrado", extra={"sucesso": False})

    itens_precificados, total = [], 0
    for item in itens:
        produto = produto_model.buscar_por_id(item["produto_id"])
        if produto is None:
            raise ValidationError(f"Produto {item['produto_id']} não encontrado", extra={"sucesso": False})
        if produto["estoque"] < item["quantidade"]:
            raise ValidationError(f"Estoque insuficiente para {produto['nome']}", extra={"sucesso": False})
        total += produto["preco"] * item["quantidade"]
        itens_precificados.append({
            "produto_id": produto["id"],
            "quantidade": item["quantidade"],
            "preco_unitario": produto["preco"],
        })

    pedido_id = pedido_model.criar_com_itens(usuario_id, itens_precificados, total)
    return {"pedido_id": pedido_id, "total": total}


def calcular_desconto(faturamento):
    for limite, percentual in DESCONTO_FAIXAS:
        if faturamento > limite:
            return faturamento * percentual
    return 0


def relatorio_vendas():
    resumo = pedido_model.resumo_vendas()
    faturamento = resumo["faturamento"]
    desconto = calcular_desconto(faturamento)
    total_pedidos = resumo["total_pedidos"]
    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": resumo["pendentes"],
        "pedidos_aprovados": resumo["aprovados"],
        "pedidos_cancelados": resumo["cancelados"],
        "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
    }
