"""Model de Produto: acesso a dados (queries parametrizadas)."""
from src.database.connection import get_db

COLUNAS = "id, nome, descricao, preco, estoque, categoria, ativo, criado_em"


def _to_dict(row):
    return dict(row) if row is not None else None


def listar():
    rows = get_db().execute(f"SELECT {COLUNAS} FROM produtos").fetchall()
    return [_to_dict(r) for r in rows]


def buscar_por_id(produto_id):
    row = get_db().execute(f"SELECT {COLUNAS} FROM produtos WHERE id = ?", (produto_id,)).fetchone()
    return _to_dict(row)


def buscar(termo="", categoria=None, preco_min=None, preco_max=None):
    condicoes, params = ["1=1"], []
    if termo:
        condicoes.append("(nome LIKE ? OR descricao LIKE ?)")
        params += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        condicoes.append("categoria = ?")
        params.append(categoria)
    if preco_min:
        condicoes.append("preco >= ?")
        params.append(preco_min)
    if preco_max:
        condicoes.append("preco <= ?")
        params.append(preco_max)
    sql = f"SELECT {COLUNAS} FROM produtos WHERE " + " AND ".join(condicoes)
    return [_to_dict(r) for r in get_db().execute(sql, params).fetchall()]


def criar(nome, descricao, preco, estoque, categoria):
    db = get_db()
    cursor = db.execute(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        (nome, descricao, preco, estoque, categoria),
    )
    db.commit()
    return cursor.lastrowid


def atualizar(produto_id, nome, descricao, preco, estoque, categoria):
    db = get_db()
    db.execute(
        "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
        (nome, descricao, preco, estoque, categoria, produto_id),
    )
    db.commit()


def deletar(produto_id):
    db = get_db()
    db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
    db.commit()


def contar():
    return get_db().execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
