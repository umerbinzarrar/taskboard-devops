# TaskBoard DevOps Lab Final

Microservices (web, task-service, stats-service) + PostgreSQL, deployed by a Jenkins pipeline
(GitHub webhook -> build -> unit tests -> Docker Hub -> Selenium -> Minikube -> Prometheus/Grafana -> cleanup).

Folders: services/, functional-tests/, k8s/, monitoring/, load/, scripts/, Jenkinsfile.
Ports: web 30080, Grafana 30030, Prometheus 30090, Locust 30089.
