// TaskBoard CI/CD pipeline - DevOps lab final project
// Fetch -> Build -> Unit tests -> Docker images -> Functional tests -> Kubernetes -> Monitoring -> Cleanup
pipeline {
    agent any
 
    parameters {
        booleanParam(name: 'RUN_CLEANUP', defaultValue: false,
            description: 'Remove the application, monitoring and images after the delay below')
        string(name: 'CLEANUP_DELAY_MINUTES', defaultValue: '15',
            description: 'Minutes to wait before cleanup, to allow verification')
    }
 
    // Start a build whenever GitHub reports a push (GitHub webhook).
    triggers {
        githubPush()
    }
 
    options {
        skipDefaultCheckout()          // the code is fetched in stage 1, where it can be shown
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
        timeout(time: 120, unit: 'MINUTES')
    }
 
    environment {
        DOCKERHUB_USER   = 'umerbinzarrar'
        IMAGE_TAG        = "${BUILD_NUMBER}"
        SERVICES         = 'task-service stats-service web'
        K8S_NAMESPACE    = 'taskboard'
        TEST_NET         = "taskboard-test-${BUILD_NUMBER}"
        DB_PASSWORD      = credentials('taskboard-db-password')
        GRAFANA_PASSWORD = credentials('grafana-admin-password')
    }
 
    stages {
        stage('1. Code Fetch') {
            steps {
                script {
                    def scm_vars = checkout scm
                    echo "Repository : ${scm_vars.GIT_URL}"
                    echo "Branch     : ${scm_vars.GIT_BRANCH}"
                    echo "Commit     : ${scm_vars.GIT_COMMIT}"
                }
                sh '''
                    echo "--- Remote ---"
                    git remote -v
                    echo "--- Last commit ---"
                    git log -1 --pretty=format:"%h %s (%an, %ar)%n"
                    echo "--- Checkout status ---"
                    git status --short --branch
                    rm -rf reports
                    ls -la
                '''
            }
        }
 
        stage('2. Code Build') {
            agent {
                docker {
                    image 'python:3.12-slim'
                    reuseNode true
                }
            }
            environment {
                HOME = '/tmp'
            }
            steps {
                sh '''
                    python --version
                    for svc in $SERVICES; do
                        echo "=== Building $svc ==="
                        cd services/$svc
                        python -m venv .venv
                        .venv/bin/pip install --no-cache-dir -q -r requirements-dev.txt
                        .venv/bin/python -m py_compile *.py
                        .venv/bin/pip list --format=freeze | grep -i -E "flask|gunicorn|psycopg|requests|prometheus"
                        cd ../..
                    done
                '''
            }
            post {
                failure {
                    echo 'Build failed: later stages will not run.'
                }
            }
        }
 
        stage('3. Unit Testing') {
            agent {
                docker {
                    image 'python:3.12-slim'
                    reuseNode true
                }
            }
            environment {
                HOME = '/tmp'
            }
            steps {
                sh '''
                    mkdir -p reports/unit
                    status=0
                    for svc in $SERVICES; do
                        echo "=== Unit tests: $svc ==="
                        (cd services/$svc && .venv/bin/python -m pytest -v -p no:cacheprovider \
                            --junitxml=../../reports/unit/$svc.xml) || status=1
                    done
                    exit $status
                '''
            }
            post {
                always {
                    junit testResults: 'reports/unit/*.xml', allowEmptyResults: true
                }
            }
        }
 
        stage('4. Docker Image Creation') {
            steps {
                script {
                    def images = []
                    for (svc in env.SERVICES.split(' ')) {
                        images.add(docker.build("${env.DOCKERHUB_USER}/taskboard-${svc}:${env.IMAGE_TAG}", "services/${svc}"))
                    }
                    docker.withRegistry('https://index.docker.io/v1/', 'dockerhub-creds') {
                        for (img in images) {
                            img.push()            // tag = build number
                            img.push('latest')
                        }
                    }
                }
                sh 'docker images --filter "reference=${DOCKERHUB_USER}/taskboard-*"'
            }
        }
 
        stage('5. Functional Testing') {
            steps {
                sh '''
                    docker network create $TEST_NET
                    docker run -d --name tb-db-$BUILD_NUMBER --network $TEST_NET --network-alias postgres \
                        --label project=taskboard \
                        -e POSTGRES_USER=taskboard -e POSTGRES_PASSWORD=taskboard -e POSTGRES_DB=taskboard \
                        postgres:16-alpine
                    for i in $(seq 1 30); do
                        docker exec tb-db-$BUILD_NUMBER pg_isready -h 127.0.0.1 -U taskboard && break
                        sleep 2
                    done
                    docker run -d --name tb-task-$BUILD_NUMBER --network $TEST_NET --network-alias task-service \
                        --label project=taskboard \
                        -e DATABASE_URL=postgresql://taskboard:taskboard@postgres:5432/taskboard \
                        $DOCKERHUB_USER/taskboard-task-service:$IMAGE_TAG
                    docker run -d --name tb-stats-$BUILD_NUMBER --network $TEST_NET --network-alias stats-service \
                        --label project=taskboard \
                        -e TASK_SERVICE_URL=http://task-service:5001 \
                        $DOCKERHUB_USER/taskboard-stats-service:$IMAGE_TAG
                    docker run -d --name tb-web-$BUILD_NUMBER --network $TEST_NET --network-alias web \
                        --label project=taskboard \
                        -e TASK_SERVICE_URL=http://task-service:5001 \
                        -e STATS_SERVICE_URL=http://stats-service:5002 \
                        -e APP_VERSION=$IMAGE_TAG \
                        $DOCKERHUB_USER/taskboard-web:$IMAGE_TAG
                    for i in $(seq 1 30); do
                        docker exec tb-web-$BUILD_NUMBER python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/')" \
                            && echo "TaskBoard test deployment is ready" && break
                        sleep 2
                    done
                    docker ps --filter label=project=taskboard
                '''
                script {
                    docker.build("taskboard-functional-tests:${env.IMAGE_TAG}", 'functional-tests')
                }
                sh '''
                    mkdir -p reports/functional
                    docker run --rm --network $TEST_NET -u $(id -u):$(id -g) \
                        -e BASE_URL=http://web:5000 \
                        -v "$WORKSPACE/reports/functional:/reports" \
                        taskboard-functional-tests:$IMAGE_TAG
                '''
            }
            post {
                always {
                    junit testResults: 'reports/functional/functional-report.xml', allowEmptyResults: true
                    archiveArtifacts artifacts: 'reports/functional/**', allowEmptyArchive: true
                    sh '''
                        docker rm -f tb-web-$BUILD_NUMBER tb-stats-$BUILD_NUMBER tb-task-$BUILD_NUMBER tb-db-$BUILD_NUMBER || true
                        docker network rm $TEST_NET || true
                    '''
                }
            }
        }
 
        stage('6. Kubernetes Deployment') {
            steps {
                sh '''
                    minikube status || minikube start --driver=docker --cpus=2 --memory=4600mb
                    minikube addons enable metrics-server
 
                    kubectl apply -f k8s/namespace.yaml
                    kubectl -n $K8S_NAMESPACE create secret generic postgres-secret \
                        --from-literal=POSTGRES_USER=taskboard \
                        --from-literal=POSTGRES_PASSWORD="$DB_PASSWORD" \
                        --from-literal=POSTGRES_DB=taskboard \
                        --dry-run=client -o yaml | kubectl apply -f -
                '''
                // Pods pull from Docker Hub with your account, which avoids the anonymous pull limit.
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds',
                        usernameVariable: 'DH_USER', passwordVariable: 'DH_TOKEN')]) {
                    sh '''
                        kubectl -n $K8S_NAMESPACE create secret docker-registry dockerhub-pull \
                            --docker-server=https://index.docker.io/v1/ \
                            --docker-username="$DH_USER" --docker-password="$DH_TOKEN" \
                            --dry-run=client -o yaml | kubectl apply -f -
                        kubectl -n $K8S_NAMESPACE patch serviceaccount default \
                            -p '{"imagePullSecrets": [{"name": "dockerhub-pull"}]}'
                    '''
                }
                sh '''
                    kubectl apply -f k8s/postgres.yaml
                    kubectl -n $K8S_NAMESPACE rollout status deployment/postgres --timeout=300s
 
                    for svc in task-service stats-service web; do
                        sed -e "s|DOCKERHUB_USER|$DOCKERHUB_USER|g" -e "s|IMAGE_TAG|$IMAGE_TAG|g" k8s/$svc.yaml \
                            | kubectl apply -f -
                    done
                    kubectl apply -f k8s/hpa.yaml
                    kubectl apply -f k8s/load-generator.yaml
 
                    for svc in task-service stats-service web; do
                        kubectl -n $K8S_NAMESPACE rollout status deployment/$svc --timeout=300s
                    done
 
                    echo "--- Deployed resources ---"
                    kubectl -n $K8S_NAMESPACE get deployments,pods,services,hpa -o wide
                    kubectl get pv
                    kubectl -n $K8S_NAMESPACE get pvc
                    echo "Web image: $(kubectl -n $K8S_NAMESPACE get deployment web -o jsonpath='{.spec.template.spec.containers[0].image}')"
 
                    bash scripts/expose-ports.sh
                    sleep 3
                    curl -sf http://localhost:30080/health && echo
                    curl -sf -o /dev/null http://localhost:30080/ && echo "TaskBoard is reachable on port 30080"
                '''
            }
        }
 
        stage('7. Prometheus / Grafana') {
            steps {
                sh '''
                    helm repo add prometheus-community https://prometheus-community.github.io/helm-charts || true
                    helm repo update
                    helm upgrade --install monitoring prometheus-community/kube-prometheus-stack \
                        --namespace monitoring --create-namespace \
                        -f monitoring/prometheus-values.yaml \
                        --set grafana.adminPassword="$GRAFANA_PASSWORD" \
                        --wait --timeout 15m
 
                    kubectl apply -f monitoring/servicemonitor.yaml
                    kubectl apply -f monitoring/grafana-dashboard.yaml
 
                    kubectl create namespace loadtest --dry-run=client -o yaml | kubectl apply -f -
                    kubectl -n loadtest create configmap locustfile --from-file=load/locustfile.py \
                        --dry-run=client -o yaml | kubectl apply -f -
                    kubectl apply -f load/locust.yaml
                    kubectl -n loadtest rollout status deployment/locust --timeout=300s
 
                    kubectl -n monitoring get pods,services
                    bash scripts/expose-ports.sh
 
                    echo "Waiting for Prometheus to scrape the TaskBoard services..."
                    sleep 45
                    curl -s http://localhost:30090/api/v1/query --data-urlencode 'query=up{namespace="taskboard"}'
                    echo
                '''
            }
        }
 
        stage('8. Cleanup') {
            when {
                expression { params.RUN_CLEANUP }
            }
            steps {
                echo "Waiting ${params.CLEANUP_DELAY_MINUTES} minutes before cleanup, for verification..."
                sleep(time: params.CLEANUP_DELAY_MINUTES.toInteger(), unit: 'MINUTES')
                sh '''
                    echo "--- Removing Kubernetes application resources ---"
                    kubectl delete namespace loadtest --ignore-not-found
                    kubectl -n $K8S_NAMESPACE delete hpa --all --ignore-not-found
                    kubectl -n $K8S_NAMESPACE delete deployments,services --all --ignore-not-found
                    kubectl -n $K8S_NAMESPACE delete pvc --all --ignore-not-found
                    kubectl delete pv taskboard-postgres-pv --ignore-not-found
                    minikube ssh -- sudo rm -rf /data/taskboard-postgres
                    kubectl delete namespace $K8S_NAMESPACE --ignore-not-found --timeout=120s || true
 
                    echo "--- Removing Prometheus and Grafana ---"
                    helm uninstall monitoring --namespace monitoring || true
                    # The operator is removed with the chart, so its custom resources can keep a finalizer
                    # that nothing clears. Clear it, and never wait for the namespace longer than 2 minutes.
                    for r in $(kubectl api-resources --api-group=monitoring.coreos.com -o name); do
                        kubectl -n monitoring get $r -o name 2>/dev/null \
                            | xargs -r -I{} kubectl -n monitoring patch {} --type=merge -p '{"metadata":{"finalizers":null}}' || true
                    done
                    kubectl delete namespace monitoring --ignore-not-found --timeout=120s || true
 
                    echo "--- Removing Docker containers and images ---"
                    pkill -f "[s]ocat TCP-LISTEN:300" || true
                    docker ps -aq --filter label=project=taskboard | xargs -r docker rm -f
                    docker images -q --filter "reference=${DOCKERHUB_USER}/taskboard-*" | sort -u | xargs -r docker rmi -f
                    docker images -q --filter "reference=taskboard-functional-tests" | sort -u | xargs -r docker rmi -f
                    docker image prune -f
 
                    echo "--- What is left ---"
                    kubectl get namespaces
                    kubectl get pv
                    docker images | grep taskboard || echo "No TaskBoard images left"
                '''
            }
        }
    }
 
    post {
        success {
            echo "TaskBoard build ${env.BUILD_NUMBER} finished. App: http://<EC2-Public-IP>:30080  Grafana: http://<EC2-Public-IP>:30030"
        }
        failure {
            echo "Build ${env.BUILD_NUMBER} failed. Open the red stage to see why."
        }
    }
}