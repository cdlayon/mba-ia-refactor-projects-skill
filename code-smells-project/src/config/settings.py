"""Configuração central da aplicação.

Nenhum segredo fica no código: valores sensíveis vêm de variáveis de ambiente
(ver .env.example). Os defaults servem apenas para desenvolvimento local.
"""
import os


def _env_bool(name, default=False):
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


class Settings:
    # Servidor
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    DEBUG = _env_bool("FLASK_DEBUG", False)
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", "5000"))
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")

    # Banco de dados
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "loja.db")

    # Segurança: operações administrativas só funcionam com token configurado
    ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")

    # Versão exposta na raiz e no /health
    API_VERSION = "1.0.0"


# ---- Regras de negócio (antes eram "magic numbers" espalhados) ----
CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
CATEGORIA_PADRAO = "geral"

STATUS_PEDIDO_VALIDOS = ("pendente", "aprovado", "enviado", "entregue", "cancelado")
STATUS_PEDIDO_INICIAL = "pendente"

NOME_PRODUTO_MIN = 2
NOME_PRODUTO_MAX = 200

# (faturamento acima de, percentual de desconto) em ordem decrescente
DESCONTO_FAIXAS = ((10000, 0.10), (5000, 0.05), (1000, 0.02))

TIPO_USUARIO_PADRAO = "cliente"
