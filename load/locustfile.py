"""Locust workload for TaskBoard: virtual users repeatedly open the board page.
 
"Connection: close" makes every request open a new connection, so the Kubernetes
Service spreads requests over all web pods, including ones added by the HPA.
"""
from locust import HttpUser, between, task
 
 
class BoardVisitor(HttpUser):
    wait_time = between(0.5, 1.5)
 
    @task
    def view_board(self):
        self.client.get("/", headers={"Connection": "close"}, name="GET /")
