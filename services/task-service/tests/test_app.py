"""Unit tests for the task service. The database layer is replaced with fakes."""
import pytest
 
import app as task_app
import db
 
 
@pytest.fixture
def client():
    task_app.app.config["TESTING"] = True
    return task_app.app.test_client()
 
 
def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
 
 
def test_list_tasks_returns_rows_from_database(client, monkeypatch):
    rows = [{"id": 1, "title": "Write report", "done": False}]
    monkeypatch.setattr(db, "list_tasks", lambda: rows)
    response = client.get("/tasks")
    assert response.status_code == 200
    assert response.get_json() == rows
 
 
def test_create_task_trims_title_and_returns_201(client, monkeypatch):
    saved = {}
 
    def fake_create(title):
        saved["title"] = title
        return {"id": 7, "title": title, "done": False}
 
    monkeypatch.setattr(db, "create_task", fake_create)
    response = client.post("/tasks", json={"title": "  Deploy to Kubernetes  "})
    assert response.status_code == 201
    assert saved["title"] == "Deploy to Kubernetes"
    assert response.get_json()["id"] == 7
 
 
@pytest.mark.parametrize("body", [{}, {"title": ""}, {"title": "   "}, {"title": 42}])
def test_create_task_rejects_missing_or_blank_title(client, body):
    response = client.post("/tasks", json=body)
    assert response.status_code == 400
    assert "error" in response.get_json()
 
 
def test_create_task_rejects_title_that_is_too_long(client):
    response = client.post("/tasks", json={"title": "x" * 201})
    assert response.status_code == 400
 
 
def test_update_task_requires_boolean_done(client):
    response = client.patch("/tasks/1", json={"done": "yes"})
    assert response.status_code == 400
 
 
def test_update_missing_task_returns_404(client, monkeypatch):
    monkeypatch.setattr(db, "set_done", lambda task_id, done: None)
    response = client.patch("/tasks/99", json={"done": True})
    assert response.status_code == 404
 
 
def test_delete_task(client, monkeypatch):
    monkeypatch.setattr(db, "delete_task", lambda task_id: task_id == 3)
    assert client.delete("/tasks/3").status_code == 204
    assert client.delete("/tasks/4").status_code == 404
 
 
def test_ready_reports_database_down(client, monkeypatch):
    def broken_ping():
        raise RuntimeError("no database")
 
    monkeypatch.setattr(db, "ping", broken_ping)
    response = client.get("/ready")
    assert response.status_code == 503
 
 
def test_metrics_endpoint_exposes_request_counter(client, monkeypatch):
    monkeypatch.setattr(db, "list_tasks", lambda: [])
    client.get("/tasks")
    body = client.get("/metrics").get_data(as_text=True)
    assert "http_requests_total" in body
    assert "http_request_duration_seconds" in body
