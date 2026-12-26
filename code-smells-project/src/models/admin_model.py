"""Operações administrativas sobre o banco (somente via rota protegida)."""
from src.database.connection import get_db


def resetar_banco():
    db = get_db()
    for tabela in ("itens_pedido", "pedidos", "produtos", "usuarios"):
        db.execute(f"DELETE FROM {tabela}")  # nomes fixos do código, sem input do usuário
    db.commit()
