# Web routes for SprintBoard, maintained by Brooke Andrie.
import os
import secrets
from pathlib import Path

from starlette.applications import Starlette
from starlette.middleware.sessions import SessionMiddleware
from starlette.requests import Request
from starlette.responses import RedirectResponse, PlainTextResponse
from starlette.routing import Route, Mount
from starlette.staticfiles import StaticFiles
from starlette.templating import Jinja2Templates

from .models import database
from .services import BoardService, STATUSES, progress

ROOT = Path(__file__).parent
TEMPLATES = Jinja2Templates(directory=ROOT / 'templates')


def redirect(path):
    return RedirectResponse(path, status_code=303)


def page(request, template, **context):
    request.session.setdefault('csrf', secrets.token_hex(24))
    return TEMPLATES.TemplateResponse(request, template, context)


def create_app(url=None, secret=None):
    sessions = database(
        url or os.getenv('DATABASE_URL', 'sqlite:///sprintboard.db')
    )

    async def handle(request: Request):
        action = request.url.path
        owner = request.session.get('user')
        form = {}
        if request.method == 'POST':
            form = await request.form()
            token = request.session.get('csrf')
            # Reject form submissions that did not originate in this session.
            if not token or not secrets.compare_digest(
                str(form.get('csrf', '')), token
            ):
                return PlainTextResponse('Invalid form token.', status_code=403)
        with sessions() as db:
            service = BoardService(db)
            try:
                if action in ('/login', '/register'):
                    if request.method == 'GET':
                        return page(request, 'auth.html', action=action)
                    method = (service.login if action == '/login'
                              else service.register)
                    user = method(str(form.get('username', '')),
                                  str(form.get('password', '')))
                    request.session.clear()
                    request.session['user'] = user.id
                    return redirect('/')
                if not owner:
                    return redirect('/login')
                if action == '/logout':
                    request.session.clear()
                    return redirect('/login')
                if action == '/':
                    projects = [
                        (p, progress(service.tasks(owner, p.id)))
                        for p in service.projects(owner)
                    ]
                    return page(request, 'index.html', projects=projects)
                if action == '/projects':
                    project = service.save_project(
                        owner, str(form.get('name', ''))
                    )
                    return redirect(f'/projects/{project.id}')
                project_id = request.path_params['project_id']
                base = f'/projects/{project_id}'
                project = service.project(owner, project_id)
                if request.method == 'GET':
                    tasks = service.tasks(owner, project_id)
                    return page(
                        request, 'board.html', project=project, tasks=tasks,
                        statuses=STATUSES, stats=progress(tasks)
                    )
                if action.endswith('/rename'):
                    service.save_project(
                        owner, str(form.get('name', '')), project_id
                    )
                elif action.endswith('/delete-project'):
                    service.delete_project(owner, project_id)
                    return redirect('/')
                elif action.endswith('/delete-task'):
                    service.delete_task(
                        owner, project_id, request.path_params['task_id']
                    )
                else:
                    service.save_task(
                        owner, project_id, str(form.get('title', '')),
                        str(form.get('description', '')),
                        str(form.get('status', 'Todo')),
                        request.path_params.get('task_id')
                    )
                return redirect(base)
            except ValueError as error:
                return page(request, 'error.html', error=str(error))
            except LookupError:
                return PlainTextResponse('Not found.', status_code=404)

    routes = [
        Route('/', handle),
        Route('/login', handle, methods=['GET', 'POST']),
        Route('/register', handle, methods=['GET', 'POST']),
        Route('/logout', handle, methods=['POST']),
        Route('/projects', handle, methods=['POST']),
        Route('/projects/{project_id:int}', handle),
        Route('/projects/{project_id:int}/rename', handle, methods=['POST']),
        Route('/projects/{project_id:int}/delete-project', handle,
              methods=['POST']),
        Route('/projects/{project_id:int}/tasks', handle, methods=['POST']),
        Route('/projects/{project_id:int}/tasks/{task_id:int}', handle,
              methods=['POST']),
        Route('/projects/{project_id:int}/tasks/{task_id:int}/delete-task',
              handle, methods=['POST']),
        Mount('/static', StaticFiles(directory=ROOT / 'static'), name='static')
    ]
    app = Starlette(routes=routes)
    app.add_middleware(
        SessionMiddleware,
        secret_key=secret or os.getenv('SECRET_KEY') or secrets.token_hex(32),
        https_only=os.getenv('HTTPS_ONLY') == '1'
    )
    return app
