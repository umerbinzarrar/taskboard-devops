"""Web front end: renders the task board and forwards actions to the backend services."""
import os
import socket
import time
 
from flask import Flask, Response, g, redirect, render_template, request, url_for
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
 
import api
 
APP_VERSION = os.environ.get("APP_VERSION", "dev")
POD_NAME = socket.gethostname()
 
app = Flask(__name__)
 
REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "endpoint", "status"])
LATENCY = Histogram("http_request_duration_seconds", "HTTP request duration", ["endpoint"])
 
 
@app.before_request
def start_timer():
    g.start = time.perf_counter()
 
 
@app.after_request
def record_metrics(response):
    endpoint = request.url_rule.rule if request.url_rule else "unknown"
    if endpoint not in ("/metrics", "/health"):
        REQUESTS.labels(request.method, endpoint, response.status_code).inc()
        LATENCY.labels(endpoint).observe(time.perf_counter() - g.start)
    return response
 
 
def render_board(error=None, status=200):
    tasks, stats = [], None
    try:
        tasks = api.get_tasks()
        stats = api.get_stats()
    except api.ServiceError as exc:
        error, status = str(exc), 503
    page = render_template(
        "index.html", tasks=tasks, stats=stats, error=error,
        version=APP_VERSION, pod_name=POD_NAME,
    )
    return page, status
 
 
@app.get("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)
 
 
@app.get("/health")
def health():
    return {"status": "ok", "version": APP_VERSION, "pod": POD_NAME}
 
 
@app.get("/")
def index():
    return render_board()
 
 
@app.post("/add")
def add():
    title = request.form.get("title", "").strip()
    if not title:
        return render_board(error="Please enter a task title.", status=400)
    try:
        api.add_task(title)
    except api.ServiceError as exc:
        return render_board(error=str(exc), status=400)
    return redirect(url_for("index"))
 
 
@app.post("/tasks/<int:task_id>/toggle")
def toggle(task_id):
    done = request.form.get("done") == "true"
    try:
        api.set_done(task_id, done)
    except api.ServiceError as exc:
        return render_board(error=str(exc), status=400)
    return redirect(url_for("index"))
 
 
@app.post("/tasks/<int:task_id>/delete")
def delete(task_id):
    try:
        api.delete_task(task_id)
    except api.ServiceError as exc:
        return render_board(error=str(exc), status=400)
    return redirect(url_for("index"))
