# White-box and black-box tests, maintained by Brooke Andrie.
import re
from types import SimpleNamespace

from starlette.testclient import TestClient

from src.app import create_app
from src.services import progress


def test_progress_branches():
    assert progress([]) == ({'Todo': 0, 'In progress': 0, 'Done': 0}, 0)
    tasks = [SimpleNamespace(status=s) for s in ('Todo', 'In progress', 'Done')]
    assert progress(tasks) == ({'Todo': 1, 'In progress': 1, 'Done': 1}, 33)


def post(client, path, **data):
    token = re.search(r'name="csrf" value="([a-f0-9]+)"', client.get(data.pop('page', '/')).text)[1]
    return client.post(path, data={'csrf': token, **data})


def register(client, name):
    assert post(client, '/register', page='/register', username=name,
                password='password123').status_code == 200


def test_project_workflow(tmp_path):
    app = create_app(f'sqlite:///{tmp_path / "test.db"}', 'test-secret')
    with TestClient(app) as client:
        register(client, 'alice')
        response = post(client, '/projects', name='Robotics')
        path = response.url.path
        assert 'Robotics' in response.text
        response = post(client, path + '/tasks', page=path, title='Build motor',
                        description='Test it', status='Todo')
        assert 'Build motor' in response.text
        task_path = path + '/tasks/1'
        response = post(client, task_path, page=path, title='Test motor',
                        description='Finished', status='Done')
        assert 'Progress: 100%' in response.text
        assert 'Test motor' in response.text
        assert 'Renamed' in post(client, path + '/rename', page=path, name='Renamed').text
        assert client.post(path + '/delete-project').status_code == 403
        post(client, '/logout')
        register(client, 'bob')
        assert client.get(path).status_code == 404
        post(client, '/logout')
        post(client, '/login', page='/login', username='alice', password='password123')
        assert 'Test motor' in client.get(path).text
        assert 'Progress: 0%' in post(client, task_path + '/delete-task', page=path).text
        assert 'Renamed' not in post(client, path + '/delete-project', page=path).text


def test_invalid_input(tmp_path):
    app = create_app(f'sqlite:///{tmp_path / "test.db"}', 'test-secret')
    with TestClient(app) as client:
        assert '3–40' in post(client, '/register', page='/register', username='x', password='short').text
        register(client, 'alice')
        assert 'Project name' in post(client, '/projects', name=' ').text
        path = post(client, '/projects', name='Project').url.path
        assert 'Invalid task status' in post(client, path + '/tasks', page=path, title='Test', status='bad').text
        post(client, '/logout')
        assert 'Invalid username' in post(client, '/login', page='/login', username='alice', password='wrong').text
        assert 'already taken' in post(client, '/register', page='/register', username='alice', password='password123').text
