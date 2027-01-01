// CSC418 Lab Final — containerised CI/CD for the Assignment Submission Portal
// Student: Azhar Mehmood (FA23-BAI-039)
// Jenkins reads this file from GitHub (Pipeline script from SCM).

pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '30'))
    }

    environment {
        IMAGE_NAME = 'fa23-bai-039-portal'
        COMPOSE_PROJECT = 'fa23-bai-039-portal'
        DOCKER_TEST_CONTAINER = "portal-docker-tests-${BUILD_NUMBER}"
        COMPOSE_TEST_CONTAINER = "portal-compose-tests-${BUILD_NUMBER}"
        DOCKERHUB_CREDENTIALS = 'dockerhub'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'git log -1 --pretty="Commit: %H%nAuthor: %an%nMessage: %s"'
            }
        }

        stage('Docker Check') {
            steps {
                sh '''
                    docker version
                    docker compose version
                '''
            }
        }

        stage('Build') {
            steps {
                sh '''
                    SHORT_SHA=$(echo "$GIT_COMMIT" | cut -c1-7)
                    n=1
                    until docker build -t "$IMAGE_NAME:$BUILD_NUMBER" -t "$IMAGE_NAME:$SHORT_SHA" -t "$IMAGE_NAME:latest" .
                    do
                      if [ "$n" -ge 5 ]; then
                        echo "docker build failed after $n attempts"
                        exit 1
                      fi
                      echo "docker build failed, retry $n/5"
                      n=$((n+1))
                      sleep 8
                    done
                    docker image ls "$IMAGE_NAME"
                '''
            }
        }

        stage('Test with Docker') {
            steps {
                sh '''
                    mkdir -p reports
                    docker rm -f "$DOCKER_TEST_CONTAINER" >/dev/null 2>&1 || true
                    set +e
                    docker run --name "$DOCKER_TEST_CONTAINER" \
                        -e DATA_DIR=/tmp/portal-test-data \
                        "$IMAGE_NAME:$BUILD_NUMBER" \
                        python -m pytest -v --junitxml=/tmp/junit.xml
                    rc=$?
                    set -e
                    docker cp "$DOCKER_TEST_CONTAINER:/tmp/junit.xml" reports/junit-docker.xml || true
                    docker rm -f "$DOCKER_TEST_CONTAINER" >/dev/null 2>&1 || true
                    exit $rc
                '''
            }
        }

        stage('Test with Compose') {
            steps {
                sh '''
                    mkdir -p reports
                    export IMAGE_TAG="$BUILD_NUMBER"
                    docker rm -f "$COMPOSE_TEST_CONTAINER" >/dev/null 2>&1 || true
                    set +e
                    docker compose -p "$COMPOSE_PROJECT" --profile test run --name "$COMPOSE_TEST_CONTAINER" --no-deps tests
                    rc=$?
                    set -e
                    docker cp "$COMPOSE_TEST_CONTAINER:/tmp/junit.xml" reports/junit-compose.xml || true
                    docker rm -f "$COMPOSE_TEST_CONTAINER" >/dev/null 2>&1 || true
                    exit $rc
                '''
            }
        }

        stage('Deploy') {
            steps {
                sh '''
                    export IMAGE_TAG="$BUILD_NUMBER"
                    docker compose -p "$COMPOSE_PROJECT" up -d --no-build --no-deps portal
                    docker compose -p "$COMPOSE_PROJECT" ps
                '''
            }
        }

        stage('Push to Docker Hub') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: env.DOCKERHUB_CREDENTIALS,
                    usernameVariable: 'DOCKERHUB_USER',
                    passwordVariable: 'DOCKERHUB_TOKEN'
                )]) {
                    sh '''
                        set +x
                        SHORT_SHA=$(echo "$GIT_COMMIT" | cut -c1-7)
                        echo "$DOCKERHUB_TOKEN" | docker login -u "$DOCKERHUB_USER" --password-stdin
                        docker tag "$IMAGE_NAME:$SHORT_SHA" "$DOCKERHUB_USER/$IMAGE_NAME:$SHORT_SHA"
                        docker push "$DOCKERHUB_USER/$IMAGE_NAME:$SHORT_SHA"
                        echo "Pushed image: https://hub.docker.com/r/$DOCKERHUB_USER/$IMAGE_NAME"
                        echo "Tag: $SHORT_SHA"
                        docker logout >/dev/null 2>&1 || true
                    '''
                }
            }
        }

        stage('Health Check') {
            steps {
                sh '''
                    export IMAGE_TAG="$BUILD_NUMBER"
                    CONTAINER=$(docker compose -p "$COMPOSE_PROJECT" ps -q portal)
                    if [ -z "$CONTAINER" ]; then
                      echo "Portal container is not running"
                      exit 1
                    fi
                    echo "Waiting for portal healthcheck..."
                    i=0
                    status="starting"
                    while [ "$i" -lt 30 ]; do
                      status=$(docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$CONTAINER")
                      echo "health=$status"
                      if [ "$status" = "healthy" ]; then
                        break
                      fi
                      i=$((i+1))
                      sleep 3
                    done
                    status=$(docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$CONTAINER")
                    if [ "$status" != "healthy" ]; then
                      echo "Portal did not become healthy"
                      docker inspect --format '{{json .State.Health}}' "$CONTAINER" || true
                      exit 1
                    fi
                    docker compose -p "$COMPOSE_PROJECT" exec -T portal python -c "import urllib.request; r = urllib.request.urlopen('http://127.0.0.1:5000/', timeout=5); print('HTTP', r.status); assert r.status == 200"
                    echo "Portal is healthy and answered HTTP 200"
                '''
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'reports/*.xml'
            sh '''
                docker rm -f "$DOCKER_TEST_CONTAINER" >/dev/null 2>&1 || true
                docker rm -f "$COMPOSE_TEST_CONTAINER" >/dev/null 2>&1 || true
                docker logout >/dev/null 2>&1 || true
            '''
        }
        success {
            echo "Build ${BUILD_NUMBER} passed. Portal deployed, image pushed, and health check succeeded."
        }
        failure {
            echo "Build ${BUILD_NUMBER} failed. Later stages were skipped when tests failed. Running portal data was left unchanged if Deploy did not run."
        }
    }
}
