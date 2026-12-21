"""Task service: stores tasks in PostgreSQL and serves them as JSON."""
import time
 
from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
 
import db
 
MAX_TITLE_LENGTH = 200
 
app = Flask(__name__)
 
REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "endpoint", "status"])
LATENCY = Histogram("http_request_duration_seconds", "HTTP request duration", ["endpoint"])
 
 
@app.before_request
def start_timer():
    g.start = time.perf_counter()
 
 
@app.after_request
def record_metrics(response):
    endpoint = request.url_rule.rule if request.url_rule else "unknown"
    if endpoint not in ("/metrics", "/health", "/ready"):
        REQUESTS.labels(request.method, endpoint, response.status_code).inc()
        LATENCY.labels(endpoint).observe(time.perf_counter() - g.start)
    return response
 
 
@app.get("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)
 
 
@app.get("/health")
def health():
    return {"status": "ok"}
 
 
@app.get("/ready")
def ready():
    try:
        db.ping()
    except Exception:
        return {"status": "unavailable", "database": "down"}, 503
    return {"status": "ok", "database": "ok"}
 
 
@app.get("/tasks")
def get_tasks():
    return jsonify(db.list_tasks())
 
 
@app.post("/tasks")
def add_task():
    data = request.get_json(silent=True) or {}
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        return {"error": "Title is required."}, 400
    title = title.strip()
    if len(title) > MAX_TITLE_LENGTH:
        return {"error": f"Title must be at most {MAX_TITLE_LENGTH} characters."}, 400
    return db.create_task(title), 201
 
 
@app.patch("/tasks/<int:task_id>")
def update_task(task_id):
    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("done"), bool):
        return {"error": "'done' must be true or false."}, 400
    task = db.set_done(task_id, data["done"])
    if task is None:
        return {"error": "Task not found."}, 404
    return task
 
 
@app.delete("/tasks/<int:task_id>")
def remove_task(task_id):
    if not db.delete_task(task_id):
        return {"error": "Task not found."}, 404
    return "", 204
