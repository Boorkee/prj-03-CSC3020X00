# Application logic, maintained by Brooke Andrie.
import hashlib
import hmac
import secrets

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .models import User, Project, Task

STATUSES = ('Todo', 'In progress', 'Done')


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        'sha256', password.encode(), bytes.fromhex(salt), 600000
    ).hex()
    return f'{salt}:{digest}'


def verify_password(password, stored):
    return hmac.compare_digest(hash_password(password, stored.split(':')[0]), stored)


class BoardService:
    def __init__(self, db):
        self.db = db

    def register(self, username, password):
        username = username.strip().lower()
        if not 3 <= len(username) <= 40 or not 8 <= len(password) <= 128:
            raise ValueError('Use a 3–40 character username and 8–128 character password.')
        user = User(username=username, password_hash=hash_password(password))
        self.db.add(user)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ValueError('Username is already taken.') from None
        return user

    def login(self, username, password):
        user = self.db.scalar(select(User).where(User.username == username.strip().lower()))
        if user and verify_password(password, user.password_hash):
            return user
        raise ValueError('Invalid username or password.')
