"""Calls from the web front end to the task and stats services."""
import os
 
import requests
 
TASK_SERVICE_URL = os.environ.get("TASK_SERVICE_URL", "http://localhost:5001").rstrip("/")
STATS_SERVICE_URL = os.environ.get("STATS_SERVICE_URL", "http://localhost:5002").rstrip("/")
TIMEOUT_SECONDS = 3
 
 
class ServiceError(Exception):
    """A backend service failed or refused the request."""
 
 
def _call(method, url, **kwargs):
    try:
        response = requests.request(method, url, timeout=TIMEOUT_SECONDS, **kwargs)
    except requests.RequestException as exc:
        raise ServiceError("A backend service is unavailable. Please try again.") from exc
    if response.status_code >= 400:
        message = "The request could not be completed."
        try:
            message = response.json().get("error", message)
        except ValueError:
            pass
        raise ServiceError(message)
    return response
 
 
def get_tasks():
    return _call("GET", f"{TASK_SERVICE_URL}/tasks").json()
 
 
def add_task(title):
    return _call("POST", f"{TASK_SERVICE_URL}/tasks", json={"title": title}).json()
 
 
def set_done(task_id, done):
    _call("PATCH", f"{TASK_SERVICE_URL}/tasks/{task_id}", json={"done": done})
 
 
def delete_task(task_id):
    _call("DELETE", f"{TASK_SERVICE_URL}/tasks/{task_id}")
 
 
def get_stats():
    return _call("GET", f"{STATS_SERVICE_URL}/stats").json()
