from config import (
    DEFAULT_PRIORITY,
    DEFAULT_STATUS,
    FINAL_STATUSES,
)
from database import db
from utils.clock import utcnow


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    # Apagar o usuário apaga suas tasks (regra declarada no model); apagar a categoria zera category_id.
    user = db.relationship('User', backref=db.backref('tasks', cascade='all, delete-orphan'))
    category = db.relationship('Category', backref='tasks')

    def is_overdue(self, now=None):
        """Task com prazo vencido e ainda não finalizada."""
        now = now or utcnow()
        return bool(self.due_date and self.due_date < now and self.status not in FINAL_STATUSES)

    def tag_list(self):
        return self.tags.split(',') if self.tags else []

    def to_dict(self, include_overdue=False):
        data = {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'tags': self.tag_list(),
        }
        if include_overdue:
            data['overdue'] = self.is_overdue()
        return data

    def to_summary_dict(self):
        """Visão resumida usada em GET /users/<id>/tasks."""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'created_at': str(self.created_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'overdue': self.is_overdue(),
        }
