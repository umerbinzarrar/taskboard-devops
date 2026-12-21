"""Stats service: asks the task service for all tasks and returns a summary."""
import os
import time
 
import requests
from flask import Flask, Response, g, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
 
TASK_SERVICE_URL = os.environ.get("TASK_SERVICE_URL", "http://localhost:5001").rstrip("/")
TIMEOUT_SECONDS = 3
 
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
 
 
def fetch_tasks():
    response = requests.get(f"{TASK_SERVICE_URL}/tasks", timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.json()
 
 
def compute_stats(tasks):
    total = len(tasks)
    done = sum(1 for task in tasks if task.get("done"))
    percent = round(done * 100 / total) if total else 0
    return {"total": total, "done": done, "pending": total - done, "percent_done": percent}
 
 
@app.get("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)
 
 
@app.get("/health")
def health():
    return {"status": "ok"}
 
 
@app.get("/stats")
def stats():
    try:
        tasks = fetch_tasks()
    except requests.RequestException:
        return {"error": "Task service unavailable."}, 503
    return compute_stats(tasks)
