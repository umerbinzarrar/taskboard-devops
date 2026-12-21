"""Unit tests for the stats service. Calls to the task service are replaced with fakes."""
import pytest
import requests
 
import app as stats_app
 
 
@pytest.fixture
def client():
    stats_app.app.config["TESTING"] = True
    return stats_app.app.test_client()
 
 
def test_compute_stats_counts_done_and_pending():
    tasks = [{"done": True}, {"done": False}, {"done": True}, {"done": False}]
    assert stats_app.compute_stats(tasks) == {
        "total": 4, "done": 2, "pending": 2, "percent_done": 50,
    }
 
 
def test_compute_stats_with_no_tasks():
    assert stats_app.compute_stats([]) == {
        "total": 0, "done": 0, "pending": 0, "percent_done": 0,
    }
 
 
def test_compute_stats_rounds_percentage():
    tasks = [{"done": True}, {"done": False}, {"done": False}]
    assert stats_app.compute_stats(tasks)["percent_done"] == 33
 
 
def test_stats_endpoint_uses_task_service(client, monkeypatch):
    monkeypatch.setattr(stats_app, "fetch_tasks", lambda: [{"done": True}, {"done": False}])
    response = client.get("/stats")
    assert response.status_code == 200
    assert response.get_json()["total"] == 2
 
 
def test_stats_endpoint_returns_503_when_task_service_is_down(client, monkeypatch):
    def unavailable():
        raise requests.ConnectionError("task service down")
 
    monkeypatch.setattr(stats_app, "fetch_tasks", unavailable)
    response = client.get("/stats")
    assert response.status_code == 503
 
 
def test_health_returns_ok(client):
    assert client.get("/health").get_json() == {"status": "ok"}
