import hashlib
import hmac
import re

from werkzeug.security import check_password_hash, generate_password_hash

from config import DEFAULT_ROLE
from database import db
from utils.clock import utcnow

_LEGACY_MD5 = re.compile(r'^[0-9a-f]{32}$')


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        """Nunca inclui a senha/hash."""
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, pwd):
        self.password = generate_password_hash(pwd)

    def check_password(self, pwd):
        """Valida a senha. Hashes MD5 legados são aceitos uma última vez e migrados para o hash seguro."""
        if _LEGACY_MD5.match(self.password or ''):
            legacy = hashlib.md5(pwd.encode(), usedforsecurity=False).hexdigest()
            if hmac.compare_digest(self.password, legacy):
                self.set_password(pwd)  # migração transparente; quem chama faz o commit
                return True
            return False
        return check_password_hash(self.password, pwd)
