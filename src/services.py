# Business logic for the SprintBoard application.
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
    return hmac.compare_digest(
        hash_password(password, stored.split(':')[0]), stored
    )


class BoardService:
    def __init__(self, db):
        self.db = db

    def register(self, username, password):
        username = username.strip().lower()
        if not 3 <= len(username) <= 40 or not 8 <= len(password) <= 128:
            raise ValueError(
                'Use a 3–40 character username and 8–128 character password.'
            )
        user = User(username=username, password_hash=hash_password(password))
        self.db.add(user)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ValueError('Username is already taken.') from None
        return user

    def login(self, username, password):
        user = self.db.scalar(
            select(User).where(User.username == username.strip().lower())
        )
        if user and verify_password(password, user.password_hash):
            return user
        raise ValueError('Invalid username or password.')

    def projects(self, owner):
        return list(self.db.scalars(
            select(Project).where(Project.owner_id == owner)
        ))

    def project(self, owner, project_id):
        project = self.db.get(Project, project_id)
        if not project or project.owner_id != owner:
            raise LookupError('Project not found.')
        return project

    def save_project(self, owner, name, project_id=None):
        name = name.strip()
        if not 1 <= len(name) <= 100:
            raise ValueError('Project name must be 1–100 characters.')
        project = (self.project(owner, project_id) if project_id
                   else Project(owner_id=owner))
        project.name = name
        self.db.add(project)
        self.db.commit()
        return project

    def tasks(self, owner, project_id):
        self.project(owner, project_id)
        return list(self.db.scalars(
            select(Task).where(Task.project_id == project_id)
        ))

    def delete_project(self, owner, project_id):
        project = self.project(owner, project_id)
        for task in self.tasks(owner, project_id):
            self.db.delete(task)
        self.db.flush()
        self.db.delete(project)
        self.db.commit()

    def task(self, owner, project_id, task_id):
        self.project(owner, project_id)
        task = self.db.get(Task, task_id)
        if not task or task.project_id != project_id:
            raise LookupError('Task not found.')
        return task

    def save_task(self, owner, project_id, title, description, status,
                  task_id=None):
        self.project(owner, project_id)
        title = title.strip()
        if not 1 <= len(title) <= 120 or len(description) > 2000:
            raise ValueError('Invalid task title or description length.')
        if status not in STATUSES:
            raise ValueError('Invalid task status.')
        task = (self.task(owner, project_id, task_id) if task_id
                else Task(project_id=project_id))
        task.title, task.description, task.status = title, description, status
        self.db.add(task)
        self.db.commit()
        return task

    def delete_task(self, owner, project_id, task_id):
        self.db.delete(self.task(owner, project_id, task_id))
        self.db.commit()


def progress(tasks):
    counts = {status: 0 for status in STATUSES}
    for task in tasks:
        counts[task.status] += 1
    total = len(tasks)
    return counts, round(100 * counts['Done'] / total) if total else 0
