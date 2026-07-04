# Sports Rules Q&A

A small FastAPI app with a single HTML page: ask a question about any sport's
rules ("What is offside?") and get an answer from OpenAI. Built primarily as a
learning project for CI/CD (GitHub Actions) and AWS deployment (EC2 + Docker).

## Architecture

- **Backend**: FastAPI (`app/main.py`), one endpoint `POST /api/ask`.
- **Frontend**: a single static page (`static/index.html`) served by FastAPI.
- **Container**: `Dockerfile` builds the app into one image.
- **CI** (`.github/workflows/ci.yml`): on every push/PR to `main` — lint
  (ruff), test (pytest), and a Docker build sanity check.
- **CD** (`.github/workflows/cd.yml`): after CI succeeds on `main` — builds
  and pushes a Docker image to GitHub Container Registry (ghcr.io), then SSHes
  into an EC2 box, pulls the new image, and restarts the container via
  `docker compose`.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # then put your real OPENAI_API_KEY in .env
uvicorn app.main:app --reload --env-file .env
```

Visit http://localhost:8000.

Run tests/lint the same way CI does:

```bash
pytest -q
ruff check app tests
```

## Run with Docker locally

```bash
docker build -t sports-rules-qa .
docker run --rm -p 8000:8000 --env-file .env sports-rules-qa
```

## Deploying to AWS EC2

### 1. Launch an EC2 instance

- Ubuntu 22.04/24.04, t3.micro is plenty.
- Security group: allow inbound TCP 22 (SSH, restrict to your IP) and TCP 80
  (HTTP, from anywhere).
- Create/download a key pair (`.pem`) — this becomes the `EC2_SSH_KEY` secret.

### 2. Install Docker on the instance

SSH in (`ssh -i your-key.pem ubuntu@<EC2_PUBLIC_IP>`) and run:

```bash
sudo apt-get update
sudo apt-get install -y docker.io docker-compose-plugin
sudo usermod -aG docker $USER
newgrp docker
mkdir -p ~/sports-rules-qa
```

Log out/in once so the `docker` group membership takes effect (needed so the
deploy script can run `docker` without `sudo`).

### 3. Add GitHub repo secrets

Repo → Settings → Secrets and variables → Actions → New repository secret:

| Secret            | Value                                                        |
|-------------------|---------------------------------------------------------------|
| `EC2_HOST`        | EC2 public IP or DNS name                                     |
| `EC2_USER`        | `ubuntu` (or your AMI's default user)                         |
| `EC2_SSH_KEY`     | Full contents of the `.pem` private key                       |
| `OPENAI_API_KEY`  | Your OpenAI API key (written into `.env` on the server)       |

`GITHUB_TOKEN` (used to push to ghcr.io) is provided automatically by
GitHub Actions — no need to create it.

### 4. Push to `main`

Every push to `main` runs CI, then — if CI passes — CD builds the image,
pushes it to `ghcr.io/<owner>/<repo>`, and deploys it to the EC2 instance.
The app ends up listening on port 80 there, so `http://<EC2_PUBLIC_IP>` should
show the UI after the first successful deploy.

### First-time image visibility

New GitHub Container Registry images are private by default. Either make the
package public (package settings on GitHub → Change visibility), or have the
EC2 box authenticate before pulling — the deploy workflow already logs in
with `GITHUB_TOKEN` on every deploy, so this only matters if you want to pull
the image manually from the instance for debugging.

## Environment variables

| Variable          | Purpose                                   | Default        |
|-------------------|--------------------------------------------|----------------|
| `OPENAI_API_KEY`  | Required. Your OpenAI API key.              | —              |
| `OPENAI_MODEL`    | Chat model to use.                          | `gpt-4o-mini`  |
