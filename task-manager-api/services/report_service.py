"""Relatórios: agregações feitas no banco (GROUP BY) em vez de loops com queries."""
from datetime import timedelta

from sqlalchemy import case, func

from config import FINAL_STATUSES, HIGH_PRIORITY_THRESHOLD, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, VALID_STATUSES
from database import db
from models.category import Category
from models.task import Task
from models.user import User
from services.user_service import get_user_or_404
from utils.clock import utcnow


def _percentage(part, total):
    return round((part / total) * 100, 2) if total > 0 else 0


def summary_report():
    now = utcnow()
    since = now - timedelta(days=RECENT_ACTIVITY_DAYS)

    by_status = dict(db.session.execute(db.select(Task.status, func.count()).group_by(Task.status)).all())
    by_priority = dict(db.session.execute(db.select(Task.priority, func.count()).group_by(Task.priority)).all())

    overdue_tasks = db.session.scalars(
        db.select(Task).where(
            Task.due_date.is_not(None), Task.due_date < now, Task.status.not_in(FINAL_STATUSES),
        ).order_by(Task.id)
    ).all()

    recent_created = db.session.scalar(db.select(func.count()).select_from(Task).where(Task.created_at >= since))
    recent_done = db.session.scalar(
        db.select(func.count()).select_from(Task).where(Task.status == 'done', Task.updated_at >= since)
    )

    # Produtividade por usuário em uma única query
    rows = db.session.execute(
        db.select(
            User.id, User.name,
            func.count(Task.id),
            func.coalesce(func.sum(case((Task.status == 'done', 1), else_=0)), 0),
        ).outerjoin(Task, Task.user_id == User.id).group_by(User.id, User.name).order_by(User.id)
    ).all()
    user_stats = [
        {
            'user_id': user_id,
            'user_name': name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': _percentage(completed, total),
        }
        for user_id, name, total, completed in rows
    ]

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': sum(by_status.values()),
            'total_users': db.session.scalar(db.select(func.count()).select_from(User)),
            'total_categories': db.session.scalar(db.select(func.count()).select_from(Category)),
        },
        'tasks_by_status': {status: by_status.get(status, 0) for status in VALID_STATUSES},
        'tasks_by_priority': {label: by_priority.get(level, 0) for level, label in PRIORITY_LABELS.items()},
        'overdue': {
            'count': len(overdue_tasks),
            'tasks': [
                {
                    'id': t.id,
                    'title': t.title,
                    'due_date': str(t.due_date),
                    'days_overdue': (now - t.due_date).days,
                }
                for t in overdue_tasks
            ],
        },
        'recent_activity': {
            'tasks_created_last_7_days': recent_created,
            'tasks_completed_last_7_days': recent_done,
        },
        'user_productivity': user_stats,
    }


def user_report(user_id):
    user = get_user_or_404(user_id)
    tasks = user.tasks
    total = len(tasks)
    counts = {status: sum(1 for t in tasks if t.status == status) for status in VALID_STATUSES}

    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': total,
            'done': counts['done'],
            'pending': counts['pending'],
            'in_progress': counts['in_progress'],
            'cancelled': counts['cancelled'],
            'overdue': sum(1 for t in tasks if t.is_overdue()),
            'high_priority': sum(1 for t in tasks if t.priority <= HIGH_PRIORITY_THRESHOLD),
            'completion_rate': _percentage(counts['done'], total),
        },
    }

