"""Composition root: monta config, banco, rotas e tratamento de erros."""
import logging

from flask import Flask
from flask_cors import CORS

from src.config.settings import Settings
from src.database.connection import close_db, init_db
from src.middlewares.error_handler import register_error_handlers
from src.views.routes import register_routes


def create_app(config_overrides=None):
    app = Flask(__name__)
    app.config.from_object(Settings)
    app.config.update(config_overrides or {})

    logging.basicConfig(level=app.config["LOG_LEVEL"], format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    CORS(app)
    init_db(app.config["DATABASE_PATH"])
    app.teardown_appcontext(close_db)
    register_routes(app)
    register_error_handlers(app)
    return app
