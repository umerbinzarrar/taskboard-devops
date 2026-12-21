"""Unit tests for the web front end. Calls to the backend services are replaced with fakes."""
import pytest
 
import api
import app as web_app
 
 
@pytest.fixture
def client(monkeypatch):
    web_app.app.config["TESTING"] = True
    monkeypatch.setattr(api, "get_tasks", lambda: [
        {"id": 1, "title": "Write Dockerfiles", "done": True},
        {"id": 2, "title": "Configure HPA", "done": False},
    ])
    monkeypatch.setattr(api, "get_stats", lambda: {
        "total": 2, "done": 1, "pending": 1, "percent_done": 50,
    })
    return web_app.app.test_client()
 
 
def test_board_lists_tasks_and_stats(client):
    response = client.get("/")
    page = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Write Dockerfiles" in page and "Configure HPA" in page
    assert '<strong id="stat-total">2</strong>' in page
 
 
def test_board_shows_version(client):
    assert 'id="version"' in client.get("/").get_data(as_text=True)
 
 
def test_add_task_redirects_to_board(client, monkeypatch):
    added = []
    monkeypatch.setattr(api, "add_task", lambda title: added.append(title))
    response = client.post("/add", data={"title": "  New task  "})
    assert response.status_code == 302
    assert added == ["New task"]
 
 
def test_blank_title_shows_error_without_calling_service(client, monkeypatch):
    def must_not_be_called(title):
        raise AssertionError("add_task should not be called")
 
    monkeypatch.setattr(api, "add_task", must_not_be_called)
    response = client.post("/add", data={"title": "   "})
    assert response.status_code == 400
    assert "Please enter a task title." in response.get_data(as_text=True)
 
 
def test_toggle_sends_new_state(client, monkeypatch):
    calls = []
    monkeypatch.setattr(api, "set_done", lambda task_id, done: calls.append((task_id, done)))
    client.post("/tasks/2/toggle", data={"done": "true"})
    assert calls == [(2, True)]
 
 
def test_delete_calls_task_service(client, monkeypatch):
    calls = []
    monkeypatch.setattr(api, "delete_task", lambda task_id: calls.append(task_id))
    assert client.post("/tasks/1/delete").status_code == 302
    assert calls == [1]
 
 
def test_board_shows_error_when_services_are_down(client, monkeypatch):
    def unavailable():
        raise api.ServiceError("A backend service is unavailable. Please try again.")
 
    monkeypatch.setattr(api, "get_tasks", unavailable)
    response = client.get("/")
    assert response.status_code == 503
    assert "A backend service is unavailable" in response.get_data(as_text=True)
