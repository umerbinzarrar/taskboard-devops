"""PostgreSQL access for the task service. Kept separate so unit tests can replace it."""
import os
import threading
 
import psycopg
from psycopg.rows import dict_row
 
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://taskboard:taskboard@localhost:5432/taskboard"
)
 
_schema_ready = False
_schema_lock = threading.Lock()
 
 
def _connect():
    global _schema_ready
    conn = psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=3)
    if not _schema_ready:
        with _schema_lock:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS tasks (
                       id SERIAL PRIMARY KEY,
                       title VARCHAR(200) NOT NULL,
                       done BOOLEAN NOT NULL DEFAULT FALSE,
                       created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                   )"""
            )
            conn.commit()
            _schema_ready = True
    return conn
 
 
def ping():
    with _connect() as conn:
        conn.execute("SELECT 1")
 
 
def list_tasks():
    with _connect() as conn:
        return conn.execute("SELECT id, title, done FROM tasks ORDER BY id").fetchall()
 
 
def create_task(title):
    with _connect() as conn:
        return conn.execute(
            "INSERT INTO tasks (title) VALUES (%s) RETURNING id, title, done", (title,)
        ).fetchone()
 
 
def set_done(task_id, done):
    with _connect() as conn:
        return conn.execute(
            "UPDATE tasks SET done = %s WHERE id = %s RETURNING id, title, done",
            (done, task_id),
        ).fetchone()
 
 
def delete_task(task_id):
    with _connect() as conn:
        return conn.execute("DELETE FROM tasks WHERE id = %s", (task_id,)).rowcount > 0
