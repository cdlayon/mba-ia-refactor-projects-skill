"""Model de Usuário. Senhas são sempre armazenadas como hash e nunca serializadas."""
from werkzeug.security import check_password_hash, generate_password_hash

from src.config.settings import TIPO_USUARIO_PADRAO
from src.database.connection import get_db

COLUNAS_PUBLICAS = "id, nome, email, tipo, criado_em"


def _to_dict(row):
    return dict(row) if row is not None else None


def listar():
    rows = get_db().execute(f"SELECT {COLUNAS_PUBLICAS} FROM usuarios").fetchall()
    return [_to_dict(r) for r in rows]


def buscar_por_id(usuario_id):
    row = get_db().execute(f"SELECT {COLUNAS_PUBLICAS} FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
    return _to_dict(row)


def existe_email(email):
    return get_db().execute("SELECT 1 FROM usuarios WHERE email = ?", (email,)).fetchone() is not None


def autenticar(email, senha):
    """Retorna os dados públicos do usuário se as credenciais forem válidas, senão None."""
    row = get_db().execute("SELECT id, nome, email, tipo, senha FROM usuarios WHERE email = ?", (email,)).fetchone()
    if row is None or not check_password_hash(row["senha"], senha):
        return None
    return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}


def criar(nome, email, senha, tipo=TIPO_USUARIO_PADRAO):
    db = get_db()
    cursor = db.execute(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        (nome, email, generate_password_hash(senha), tipo),
    )
    db.commit()
    return cursor.lastrowid


def contar():
    return get_db().execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
