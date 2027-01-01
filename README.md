# CSC418 Lab Final — Containerised CI for the Assignment Submission Portal

**Student:** Azhar Mehmood · **Reg:** FA23-BAI-039 · **Course:** CSC418 DevOps · COMSATS Attock

This is the midterm Assignment Submission Portal, updated so it can run in Docker, keep submissions in a named volume, and be built, tested, and deployed by Jenkins.

**GitHub:** https://github.com/azhar-fullstack/devops-labmid-portal

The midterm GitHub Actions workflow and report receiver are still in the repository. They are not part of this lab final.

## What changed from the midterm

- Submissions are stored in one data directory (`DATA_DIR`, default `./data`)
- Port comes from `PORT` (default `5000`)
- The app listens on `0.0.0.0` so it can be reached from outside a container
- The three midterm tests still pass, and they use temporary storage only

## Run locally (no Docker)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000

```powershell
python -m pytest -v
```

## Method 1 — Dockerfile

```powershell
docker build -t fa23-bai-039-portal:local .

docker volume create fa23-bai-039-portal-data

docker run -d --name fa23-bai-039-portal -p 5000:5000 `
  -e DATA_DIR=/data -e PORT=5000 `
  -v fa23-bai-039-portal-data:/data `
  fa23-bai-039-portal:local
```

Open http://127.0.0.1:5000 and save a submission.

Run the tests from the same image (tests use their own temporary folder):

```powershell
docker run --rm -e DATA_DIR=/tmp/portal-test-data fa23-bai-039-portal:local python -m pytest -v
```

Prove persistence:

```powershell
docker rm -f fa23-bai-039-portal
docker run -d --name fa23-bai-039-portal -p 5000:5000 `
  -e DATA_DIR=/data -e PORT=5000 `
  -v fa23-bai-039-portal-data:/data `
  fa23-bai-039-portal:local
```

Reload the page. The saved submission is still listed.

## Method 2 — Docker Compose

```powershell
docker compose up -d
```

Open http://127.0.0.1:5000

Run the tests in the Compose test service:

```powershell
docker compose --profile test run --rm --no-deps tests
```

Show that submissions survive Compose restarts:

```powershell
docker compose down
docker compose up -d
```

`docker compose down` removes the containers and network, but **keeps** the named volume `fa23-bai-039-portal-data`.  
`docker compose down -v` would also **delete** that volume, so saved submissions would be lost.

## Jenkins pipeline

Jenkins job name: `fa23-bai-039-lab-final`  
Jenkins job type: **Pipeline script from SCM**, reading `Jenkinsfile` from `main`.

Every push to GitHub starts a build through a webhook (ngrok tunnel to local Jenkins). Poll SCM is not used.

Stages, in order:

1. **Checkout**
2. **Docker Check** — prints `docker version` and `docker compose version`
3. **Build** — builds the image and tags it with the Jenkins build number and commit SHA
4. **Test with Docker** — `docker run` of that image
5. **Test with Compose** — Compose test service
6. **Deploy** — only if both test stages pass; starts/updates the portal with the same named volume
7. **Push to Docker Hub** — after a passing build, logs in with the Jenkins credential `dockerhub` and pushes the image tagged with the commit SHA
8. **Health Check** — waits until the portal container is healthy and answers HTTP 200; the build fails if it does not

A failing test fails the build, skips Deploy and later stages, and leaves the running portal and its data unchanged. JUnit results are published in Jenkins. Temporary test containers are removed after every run.

Docker Hub image:
https://hub.docker.com/r/azharmehmood32/fa23-bai-039-portal

The Docker Hub username and token stay in the Jenkins credentials store, not in this repository.

GitHub token / Jenkins login stay in the Jenkins credentials store, not in this repository.

The Compose `portal` service has a healthcheck. You can inspect it with:

```powershell
docker compose ps
docker inspect --format "{{.State.Health.Status}}" fa23-bai-039-portal-portal-1
```

## Demo (Task 6)

1. Push a passing change. Jenkins starts by itself, tests pass, portal is deployed.
2. Save a submission in http://127.0.0.1:5000
3. Push a defect. Build fails, Deploy is skipped, saved submission is still there.
4. Fix the defect and push. Build passes, portal is redeployed, submission is still there.
5. Show the volume:

```powershell
docker volume ls
docker volume inspect fa23-bai-039-portal-data
```

## Author

Azhar Mehmood — FA23-BAI-039
