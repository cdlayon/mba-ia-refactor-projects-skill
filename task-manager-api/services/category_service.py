"""Regras de negócio de categorias (sem HTTP)."""
from sqlalchemy import func

from database import db
from middlewares.error_handler import NotFoundError
from models.category import Category
from models.task import Task
from utils.validators import validate_category_payload


def get_category_or_404(category_id):
    category = db.session.get(Category, category_id)
    if category is None:
        raise NotFoundError('Categoria não encontrada')
    return category


def list_categories():
    counts = dict(db.session.execute(db.select(Task.category_id, func.count()).group_by(Task.category_id)).all())
    categories = db.session.scalars(db.select(Category).order_by(Category.id))
    return [{**c.to_dict(), 'task_count': counts.get(c.id, 0)} for c in categories]


def create_category(payload):
    fields = validate_category_payload(payload)
    fields.setdefault('description', '')
    category = Category(**fields)
    db.session.add(category)
    db.session.commit()
    return category.to_dict()


def update_category(category_id, payload):
    category = get_category_or_404(category_id)
    for key, value in validate_category_payload(payload, partial=True).items():
        setattr(category, key, value)
    db.session.commit()
    return category.to_dict()


def delete_category(category_id):
    category = get_category_or_404(category_id)
    db.session.delete(category)  # tasks ficam sem categoria (SET NULL)
    db.session.commit()
