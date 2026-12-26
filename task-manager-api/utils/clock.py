"""Relógio central. Substitui datetime.utcnow() (deprecated no Python 3.12).

Mantém datetimes *naive* em UTC para continuar compatível com as colunas DateTime existentes.
"""
from datetime import datetime, timezone


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)
