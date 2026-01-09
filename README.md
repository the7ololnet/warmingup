# MailFlow AI — Production-Ready Email Warmup (SMTP + IMAP + ARQ)

This repository contains a Docker-Compose deployable Email Warmup system:

- **Backend**: FastAPI (async) + PostgreSQL (async SQLAlchemy)
- **Worker**: ARQ (Redis) for daily warmup sending + IMAP engagement + AI replies
- **Frontend**: React (Vite) + Tailwind CSS, live dashboard + live system logs

## Key production requirements covered

- **No Decimal in API**: all percentage/rate fields use **`float`** in DB (`Float`) and Pydantic.
- **No SSH**: SMTP Auth for sending; PowerMTA adapter is HTTP/webhook based (no paramiko).
- **Security**: SMTP/IMAP/proxy passwords are encrypted at rest using **Fernet** (`cryptography`).
- **IMAP proxies**: per-connection proxy support (no global `socks.set_default_proxy`).

## Services

- **API**: `http://SERVER_IP:8000`
- **Frontend**: `http://SERVER_IP:3000`

## Ubuntu 22.04 Installation (step-by-step)

### 1) Install Docker + Compose

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker $USER
newgrp docker
```

### 2) Configure environment

Copy `.env.example` to `.env` and set secrets:

```bash
cp .env.example .env
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Put the generated value into `FERNET_KEY` in `.env`.

Optional:
- Set `OPENAI_API_KEY` to enable AI replies.
- Set `PMTA_WEBHOOK_SECRET` to verify webhook posts.

### 3) Start the stack

```bash
docker compose up -d --build
docker compose ps
```

### 4) Create seed mailboxes + accounts (required to send)

You need at least one **seed mailbox** for warmup sending.

Create seed mailbox:

```bash
curl -sS -X POST http://localhost:8000/api/v1/seeds \
  -H 'content-type: application/json' \
  -d '{"email":"seed1@yourdomain.com","is_active":true}'
```

Create a sending account (SMTP + IMAP):

```bash
curl -sS -X POST http://localhost:8000/api/v1/accounts \
  -H 'content-type: application/json' \
  -d '{
    "email":"sender@yourdomain.com",
    "display_name":"Sender",
    "smtp_host":"smtp.yourdomain.com",
    "smtp_port":587,
    "smtp_username":"sender@yourdomain.com",
    "smtp_password":"APP_PASSWORD_OR_SMTP_PASS",
    "smtp_use_tls":true,
    "imap_host":"imap.yourdomain.com",
    "imap_port":993,
    "imap_username":"sender@yourdomain.com",
    "imap_password":"APP_PASSWORD_OR_IMAP_PASS",
    "proxy_type":null,
    "proxy_host":null,
    "proxy_port":null,
    "proxy_username":null,
    "proxy_password":null
  }'
```

Attach/enable warmup plan:

```bash
ACCOUNT_ID=$(curl -sS http://localhost:8000/api/v1/accounts | python3 -c "import sys,json; print(json.load(sys.stdin)[0]['id'])")
curl -sS -X POST "http://localhost:8000/api/v1/accounts/$ACCOUNT_ID/plan" \
  -H 'content-type: application/json' \
  -d '{
    "is_active":true,
    "min_daily_volume":5,
    "max_daily_volume":12,
    "open_rate":0.65,
    "reply_rate":0.25,
    "spam_rescue_rate":0.15,
    "recovery_mode_threshold":0.4
  }'
```

### 5) Validate UI + logs

- Open the dashboard: `http://localhost:3000`
- API health: `http://localhost:8000/health`
- Live stats: `http://localhost:8000/api/v1/stats/overview`
- Live logs: `http://localhost:8000/api/v1/logs?limit=200`

## Deployment commands (Ubuntu 22.04)

```bash
git pull
cp .env.example .env   # only first time
docker compose up -d --build
docker compose logs -f --tail=200 api
docker compose logs -f --tail=200 worker
```

## Notes

- **Daily warmup loop** runs via ARQ cron (default: 02:10 UTC). Adjust in `backend/app/workers/worker.py`.
- **AI replies** run every 5 minutes if `OPENAI_API_KEY` is set.
- **PowerMTA** integration is implemented without SSH. Use `/api/v1/pmta/webhook` (recommended) or configure an HTTP events endpoint and poll it from your infra.