"""Tratamento de erros centralizado (substitui o try/except repetido em cada handler)."""
import logging
import sqlite3

from flask import jsonify
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)


class AppError(Exception):
    status_code = 500

    def __init__(self, message, status_code=None, extra=None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code
        self.extra = extra or {}


class ValidationError(AppError):
    status_code = 400


class AuthError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify({"erro": err.message, **err.extra}), err.status_code

    @app.errorhandler(sqlite3.IntegrityError)
    def handle_integrity_error(err):
        logger.warning("Violação de integridade: %s", err)
        return jsonify({"erro": "Operação viola a integridade dos dados (registro em uso ou duplicado)"}), 409

    @app.errorhandler(HTTPException)
    def handle_http_error(err):
        return jsonify({"erro": err.description}), err.code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        logger.exception("Erro inesperado: %s", err)
        return jsonify({"erro": "Erro interno do servidor"}), 500
