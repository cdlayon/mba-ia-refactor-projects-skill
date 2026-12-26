"""Regras de negócio de tasks (sem HTTP)."""
import logging

from sqlalchemy import func
from sqlalchemy.orm import joinedload

from config import FINAL_STATUSES, VALID_STATUSES
from database import db
from middlewares.error_handler import NotFoundError
from models.category import Category
from models.task import Task
from models.user import User
from utils.clock import utcnow
from utils.validators import parse_int_arg, validate_task_payload

logger = logging.getLogger(__name__)


def get_task_or_404(task_id):
    task = db.session.get(Task, task_id)
    if task is None:
        raise NotFoundError('Task não encontrada')
    return task


def _ensure_relations_exist(fields):
    if fields.get('user_id') and db.session.get(User, fields['user_id']) is None:
        raise NotFoundError('Usuário não encontrado')
    if fields.get('category_id') and db.session.get(Category, fields['category_id']) is None:
        raise NotFoundError('Categoria não encontrada')


def list_tasks():
    """Lista tasks com nome do usuário/categoria em uma única query (sem N+1)."""
    stmt = (
        db.select(Task)
        .options(joinedload(Task.user), joinedload(Task.category))
        .order_by(Task.id)
    )
    result = []
    for task in db.session.scalars(stmt).unique():
        data = task.to_dict(include_overdue=True)
        data['user_name'] = task.user.name if task.user else None
        data['category_name'] = task.category.name if task.category else None
        result.append(data)
    return result


def get_task(task_id):
    return get_task_or_404(task_id).to_dict(include_overdue=True)


def create_task(payload):
    fields = validate_task_payload(payload)
    _ensure_relations_exist(fields)
    task = Task(**fields)
    db.session.add(task)
    db.session.commit()
    logger.info('Task criada: %s - %s', task.id, task.title)
    return task.to_dict()


def update_task(task_id, payload):
    task = get_task_or_404(task_id)
    fields = validate_task_payload(payload, partial=True)
    _ensure_relations_exist(fields)
    for key, value in fields.items():
        setattr(task, key, value)
    task.updated_at = utcnow()
    db.session.commit()
    logger.info('Task atualizada: %s', task.id)
    return task.to_dict()


def delete_task(task_id):
    task = get_task_or_404(task_id)
    db.session.delete(task)
    db.session.commit()
    logger.info('Task deletada: %s', task_id)


def search_tasks(args):
    stmt = db.select(Task)
    query = args.get('q', '')
    if query:
        pattern = f'%{query}%'
        stmt = stmt.where(db.or_(Task.title.like(pattern), Task.description.like(pattern)))
    if args.get('status'):
        stmt = stmt.where(Task.status == args['status'])
    if args.get('priority'):
        stmt = stmt.where(Task.priority == parse_int_arg(args['priority'], 'priority'))
    if args.get('user_id'):
        stmt = stmt.where(Task.user_id == parse_int_arg(args['user_id'], 'user_id'))
    return [t.to_dict() for t in db.session.scalars(stmt.order_by(Task.id))]


def count_overdue(now=None):
    """Conta tasks atrasadas direto no banco (mesma regra de Task.is_overdue)."""
    now = now or utcnow()
    stmt = db.select(func.count()).select_from(Task).where(
        Task.due_date.is_not(None),
        Task.due_date < now,
        Task.status.not_in(FINAL_STATUSES),
    )
    return db.session.scalar(stmt)


def task_stats():
    by_status = dict(db.session.execute(db.select(Task.status, func.count()).group_by(Task.status)).all())
    total = sum(by_status.values())
    done = by_status.get('done', 0)
    stats = {'total': total}
    stats.update({status: by_status.get(status, 0) for status in VALID_STATUSES})
    stats['overdue'] = count_overdue()
    stats['completion_rate'] = round((done / total) * 100, 2) if total > 0 else 0
    return stats
