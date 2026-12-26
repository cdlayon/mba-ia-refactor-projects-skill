"""Model de Pedido: persistência de pedidos e itens (sem N+1)."""
from src.config.settings import STATUS_PEDIDO_INICIAL
from src.database.connection import get_db
from src.middlewares.error_handler import ValidationError

_SQL_PEDIDOS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
    {where}
    ORDER BY p.id, i.id
"""


def _agrupar(rows):
    """Agrupa as linhas do JOIN em pedidos com a lista de itens."""
    pedidos = {}
    for r in rows:
        pedido = pedidos.setdefault(r["id"], {
            "id": r["id"],
            "usuario_id": r["usuario_id"],
            "status": r["status"],
            "total": r["total"],
            "criado_em": r["criado_em"],
            "itens": [],
        })
        if r["produto_id"] is not None:
            pedido["itens"].append({
                "produto_id": r["produto_id"],
                "produto_nome": r["produto_nome"] or "Desconhecido",
                "quantidade": r["quantidade"],
                "preco_unitario": r["preco_unitario"],
            })
    return list(pedidos.values())


def listar_todos():
    return _agrupar(get_db().execute(_SQL_PEDIDOS.format(where="")).fetchall())


def listar_por_usuario(usuario_id):
    sql = _SQL_PEDIDOS.format(where="WHERE p.usuario_id = ?")
    return _agrupar(get_db().execute(sql, (usuario_id,)).fetchall())


def criar_com_itens(usuario_id, itens_precificados, total):
    """Grava pedido, itens e baixa de estoque em uma única transação.

    `itens_precificados`: lista de dicts com produto_id, quantidade e preco_unitario.
    """
    db = get_db()
    try:
        pedido_id = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, STATUS_PEDIDO_INICIAL, total),
        ).lastrowid
        for item in itens_precificados:
            db.execute(
                "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                (pedido_id, item["produto_id"], item["quantidade"], item["preco_unitario"]),
            )
            baixa = db.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                (item["quantidade"], item["produto_id"], item["quantidade"]),
            )
            if baixa.rowcount == 0:
                raise ValidationError("Estoque insuficiente", extra={"sucesso": False})
        db.commit()
        return pedido_id
    except Exception:
        db.rollback()
        raise


def atualizar_status(pedido_id, novo_status):
    db = get_db()
    db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
    db.commit()


def resumo_vendas():
    """Agregações do relatório em uma única query."""
    row = get_db().execute("""
        SELECT COUNT(*) AS total_pedidos,
               COALESCE(SUM(total), 0) AS faturamento,
               COALESCE(SUM(status = 'pendente'), 0) AS pendentes,
               COALESCE(SUM(status = 'aprovado'), 0) AS aprovados,
               COALESCE(SUM(status = 'cancelado'), 0) AS cancelados
        FROM pedidos
    """).fetchone()
    return dict(row)


def contar():
    return get_db().execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]
