# PodForger Production Deployment Guide

**Platform**: Dokploy on Hetzner VPS + Cloudflare R2
**Last Updated**: 2025-12-31
**Estimated Setup Time**: 2-4 hours
**Monthly Cost**: ~$8-10

---

## Overview

This guide covers deploying PodForger to production using:

| Component | Service | Cost |
|-----------|---------|------|
| **VPS** | Hetzner CX33 (4 vCPU, 8GB RAM, 80GB SSD) | ~$6/month |
| **PaaS** | Dokploy (self-hosted, open-source) | Free |
| **Object Storage** | Cloudflare R2 (audio files + backups) | ~$1-2/month |
| **VPN** | Tailscale (home server connection) | Free |
| **SSL** | Let's Encrypt (via Dokploy/Traefik) | Free |
| **Domain** | Your registrar | ~$1/month (amortized) |

**Architecture**:
```
┌─────────────────────────────────────────────────────────────────┐
│                    HETZNER CX33 (~$6/month)                     │
│                         Dokploy                                  │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐        │
│  │ Traefik  │  │ Next.js  │  │ FastAPI  │  │PostgreSQL│        │
│  │ (SSL)    │  │ Frontend │  │ Backend  │  │   DB     │        │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘        │
│                      │              │             │              │
│                      │   Workers x3 │             │              │
│                      │              │             │              │
└──────────────────────┼──────────────┼─────────────┼──────────────┘
                       │              │             │
          ┌────────────┼──────────────┘             │
          │ Tailscale  │                            │
          ▼            ▼                            ▼
┌─────────────────┐  ┌─────────────────────────────────────────┐
│   HOME SERVER   │  │           CLOUDFLARE R2                 │
│   RTX 5090      │  │  ┌─────────────┐  ┌─────────────────┐   │
│ ┌─────────────┐ │  │  │ Audio Files │  │ Database Backups│   │
│ │VibeVoice TTS│ │  │  │ podcasts/*  │  │ backups/*.gz    │   │
│ │ Chatterbox  │ │  │  └─────────────┘  └─────────────────┘   │
│ │ Ollama LLM  │ │  └─────────────────────────────────────────┘
│ └─────────────┘ │
└─────────────────┘
```

---

## Prerequisites

Before starting, ensure you have:

- [ ] Domain name (e.g., `podforger.com`) with DNS access
- [ ] Credit card for Hetzner and Cloudflare (free tiers available)
- [ ] SSH key pair for server access
- [ ] Tailscale account (free)
- [ ] Home server with TTS services running (VibeVoice/Chatterbox)
- [ ] Git repository with PodForger code

---

## Phase 1: Account Setup (15 minutes)

### 1.1 Create Hetzner Account

1. Go to [Hetzner Cloud](https://www.hetzner.com/cloud)
2. Create account and add payment method
3. Navigate to Cloud Console

### 1.2 Create Cloudflare Account

1. Go to [Cloudflare](https://dash.cloudflare.com/sign-up)
2. Create free account
3. Add your domain (optional but recommended for CDN)

### 1.3 Generate Secrets

Run locally to generate secure passwords:

```bash
# Generate strong passwords
openssl rand -base64 32  # For POSTGRES_PASSWORD
openssl rand -base64 32  # For SECRET_KEY
openssl rand -base64 32  # For NEXTAUTH_SECRET
```

Save these securely - you'll need them later.

---

## Phase 2: Provision Hetzner VPS (15 minutes)

### 2.1 Create Server

1. In Hetzner Cloud Console, click **Add Server**
2. Select:
   - **Location**: Choose closest to your users (eu-central, us-east, etc.)
   - **Image**: Ubuntu 24.04
   - **Type**: CX33 (Shared vCPU, 4 vCPU, 8 GB RAM, 80 GB SSD)
   - **Networking**: Enable IPv4 and IPv6
   - **SSH Key**: Add your public key
   - **Name**: `podforger-prod`

3. Click **Create & Buy Now** (~$6/month)

### 2.2 Configure Firewall

1. Go to **Firewalls** → **Create Firewall**
2. Add inbound rules:

| Protocol | Port | Source | Description |
|----------|------|--------|-------------|
| TCP | 22 | Any | SSH |
| TCP | 80 | Any | HTTP |
| TCP | 443 | Any | HTTPS |

3. Apply to `podforger-prod` server

### 2.3 Initial Server Setup

SSH into your new server:

```bash
ssh root@YOUR_SERVER_IP
```

Update system and install essentials:

```bash
# Update system
apt update && apt upgrade -y

# Install required packages
apt install -y curl git htop

# Create non-root user (optional but recommended)
adduser podforger
usermod -aG sudo podforger

# Copy SSH key to new user
mkdir -p /home/podforger/.ssh
cp ~/.ssh/authorized_keys /home/podforger/.ssh/
chown -R podforger:podforger /home/podforger/.ssh
chmod 700 /home/podforger/.ssh
chmod 600 /home/podforger/.ssh/authorized_keys
```

---

## Phase 3: Install Tailscale (10 minutes)

### 3.1 Install on VPS

```bash
# Install Tailscale
curl -fsSL https://tailscale.com/install.sh | sh

# Authenticate and connect
sudo tailscale up

# Get Tailscale IP
tailscale ip -4
# Note this IP (e.g., 100.x.x.x)
```

### 3.2 Verify Home Server Connection

Your home server should already have Tailscale. Verify connectivity:

```bash
# From VPS, ping home server
ping 100.y.y.y  # Your home server's Tailscale IP

# Test TTS service
curl http://100.y.y.y:5055/health

# Test Ollama
curl http://100.y.y.y:11434/api/tags
```

---

## Phase 4: Install Dokploy (5 minutes)

### 4.1 One-Command Installation

```bash
# Install Dokploy
curl -sSL https://dokploy.com/install.sh | sh
```

This installs:
- Docker and Docker Compose
- Dokploy management UI
- Traefik reverse proxy

### 4.2 Access Dokploy Dashboard

1. Open browser: `http://YOUR_SERVER_IP:3000`
2. Create admin account
3. Complete initial setup wizard

### 4.3 Configure Domain

In Dokploy dashboard:

1. Go to **Settings** → **Server**
2. Set **Server Domain**: `dokploy.podforger.com` (or your subdomain)
3. Dokploy will auto-configure SSL via Let's Encrypt

---

## Phase 5: Configure Cloudflare R2 (15 minutes)

### 5.1 Create R2 Bucket for Audio Files

1. In Cloudflare dashboard, go to **R2 Object Storage**
2. Click **Create bucket**
3. Name: `podforger-audio`
4. Location: Auto (or closest to your VPS)

### 5.2 Create R2 Bucket for Backups

1. Create another bucket
2. Name: `podforger-backups`

### 5.3 Generate API Tokens

1. Go to **R2** → **Manage R2 API Tokens**
2. Click **Create API Token**
3. Permissions: **Object Read & Write**
4. Specify buckets: `podforger-audio`, `podforger-backups`
5. Save the credentials:

```
Account ID: <your-account-id>
Access Key ID: <generated-key>
Secret Access Key: <generated-secret>
Endpoint: https://<account-id>.r2.cloudflarestorage.com
```

### 5.4 Configure Public Access (for Audio CDN)

1. Go to bucket `podforger-audio` → **Settings**
2. Enable **Public Access** or connect to a custom domain
3. Note the public URL: `https://pub-xxx.r2.dev` or your custom domain

---

## Phase 6: Configure Dokploy Backup Destination (15 minutes)

### 6.1 Add S3-Compatible Destination

In Dokploy dashboard:

1. Go to **Settings** → **S3 Destinations**
2. Click **Add Destination**
3. Configure:

| Field | Value |
|-------|-------|
| Name | `cloudflare-r2` |
| Endpoint | `https://<account-id>.r2.cloudflarestorage.com` |
| Bucket | `podforger-backups` |
| Access Key | Your R2 Access Key ID |
| Secret Key | Your R2 Secret Access Key |
| Region | `auto` |

4. Click **Test Connection** to verify
5. Save

---

## Phase 7: Deploy PodForger Application (30 minutes)

### 7.1 Prepare Docker Compose for Dokploy

Create a new file `docker-compose.dokploy.yml` in your repository:

```yaml
version: '3.8'

services:
  # PostgreSQL Database
  postgres:
    image: postgres:15-alpine
    restart: always
    environment:
      POSTGRES_DB: ${POSTGRES_DB:-podforger}
      POSTGRES_USER: ${POSTGRES_USER:-podforger}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-podforger}"]
      interval: 10s
      timeout: 5s
      retries: 5

  # FastAPI Backend
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile.prod
    restart: always
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      - DATABASE_URL=postgresql+asyncpg://${POSTGRES_USER:-podforger}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB:-podforger}
      - ENVIRONMENT=production
      - DEBUG=false
      - SECRET_KEY=${SECRET_KEY}
      - ALLOWED_HOSTS=${ALLOWED_HOSTS}
      - CORS_ORIGINS=${CORS_ORIGINS}
      # Home server services (via Tailscale)
      - OLLAMA_URL=${OLLAMA_URL}
      - AUDIO_API_URL=${AUDIO_API_URL}
      - TRAFILATURA_API_URL=${TRAFILATURA_API_URL}
      - LANGFUSE_URL=${LANGFUSE_URL}
      - LANGFUSE_SECRET_KEY=${LANGFUSE_SECRET_KEY}
      - LANGFUSE_PUBLIC_KEY=${LANGFUSE_PUBLIC_KEY}
      # Cloudflare R2 Storage
      - STORAGE_MODE=s3
      - S3_EPISODE_BUCKET=${S3_EPISODE_BUCKET}
      - S3_ENDPOINT_URL=${S3_ENDPOINT_URL}
      - AWS_ACCESS_KEY_ID=${AWS_ACCESS_KEY_ID}
      - AWS_SECRET_ACCESS_KEY=${AWS_SECRET_ACCESS_KEY}
      - AWS_REGION=auto
      - CDN_BASE_URL=${CDN_BASE_URL}
      # Email
      - SMTP_HOST=${SMTP_HOST}
      - SMTP_PORT=${SMTP_PORT}
      - SMTP_USER=${SMTP_USER}
      - SMTP_PASSWORD=${SMTP_PASSWORD}
      - SMTP_FROM=${SMTP_FROM}
      # Stripe
      - STRIPE_SECRET_KEY=${STRIPE_SECRET_KEY}
      - STRIPE_WEBHOOK_SECRET=${STRIPE_WEBHOOK_SECRET}
      # LLM Providers
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - TAVILY_API_KEY=${TAVILY_API_KEY}
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.backend.rule=Host(`api.podforger.com`)"
      - "traefik.http.routers.backend.entrypoints=websecure"
      - "traefik.http.routers.backend.tls.certresolver=letsencrypt"
      - "traefik.http.services.backend.loadbalancer.server.port=8000"
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

  # Background Workers (scaled via replicas)
  worker:
    build:
      context: ./backend
      dockerfile: Dockerfile.prod
    restart: always
    depends_on:
      postgres:
        condition: service_healthy
    deploy:
      replicas: 3
    environment:
      - DATABASE_URL=postgresql+asyncpg://${POSTGRES_USER:-podforger}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB:-podforger}
      - ENVIRONMENT=production
      - SECRET_KEY=${SECRET_KEY}
      - OLLAMA_URL=${OLLAMA_URL}
      - AUDIO_API_URL=${AUDIO_API_URL}
      - TRAFILATURA_API_URL=${TRAFILATURA_API_URL}
      - LANGFUSE_URL=${LANGFUSE_URL}
      - LANGFUSE_SECRET_KEY=${LANGFUSE_SECRET_KEY}
      - LANGFUSE_PUBLIC_KEY=${LANGFUSE_PUBLIC_KEY}
      - STORAGE_MODE=s3
      - S3_EPISODE_BUCKET=${S3_EPISODE_BUCKET}
      - S3_ENDPOINT_URL=${S3_ENDPOINT_URL}
      - AWS_ACCESS_KEY_ID=${AWS_ACCESS_KEY_ID}
      - AWS_SECRET_ACCESS_KEY=${AWS_SECRET_ACCESS_KEY}
      - AWS_REGION=auto
    command: python -m app.worker
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

  # Next.js Frontend
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.prod
      args:
        - NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL}
    restart: always
    environment:
      - NODE_ENV=production
      - NEXTAUTH_URL=${NEXTAUTH_URL}
      - NEXTAUTH_SECRET=${NEXTAUTH_SECRET}
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.frontend.rule=Host(`podforger.com`) || Host(`www.podforger.com`)"
      - "traefik.http.routers.frontend.entrypoints=websecure"
      - "traefik.http.routers.frontend.tls.certresolver=letsencrypt"
      - "traefik.http.services.frontend.loadbalancer.server.port=3000"
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

volumes:
  postgres_data:

networks:
  default:
    name: podforger-network
```

### 7.2 Create Application in Dokploy

1. In Dokploy dashboard, go to **Projects** → **Create Project**
2. Name: `podforger`
3. Click **Add Service** → **Application** → **Docker Compose**
4. Configure:

| Field | Value |
|-------|-------|
| Source | Git Repository |
| Repository URL | Your GitHub/GitLab URL |
| Branch | `main` |
| Build Path | `/` |
| Compose File | `docker-compose.dokploy.yml` |

### 7.3 Configure Environment Variables

In Dokploy, go to **Environment** tab and add:

```bash
# Database
POSTGRES_DB=podforger
POSTGRES_USER=podforger
POSTGRES_PASSWORD=<your-generated-password>

# Backend Security
SECRET_KEY=<your-generated-secret>
ALLOWED_HOSTS=api.podforger.com,podforger.com
CORS_ORIGINS=https://podforger.com,https://www.podforger.com

# Home Server (Tailscale IPs)
OLLAMA_URL=http://100.y.y.y:11434
AUDIO_API_URL=http://100.y.y.y:5055
TRAFILATURA_API_URL=http://100.y.y.y:3002
LANGFUSE_URL=http://100.y.y.y:3001

# Langfuse
LANGFUSE_SECRET_KEY=<your-langfuse-secret>
LANGFUSE_PUBLIC_KEY=<your-langfuse-public>

# Cloudflare R2
STORAGE_MODE=s3
S3_EPISODE_BUCKET=podforger-audio
S3_ENDPOINT_URL=https://<account-id>.r2.cloudflarestorage.com
AWS_ACCESS_KEY_ID=<your-r2-access-key>
AWS_SECRET_ACCESS_KEY=<your-r2-secret-key>
CDN_BASE_URL=https://pub-xxx.r2.dev

# Frontend
NEXT_PUBLIC_API_URL=https://api.podforger.com
NEXTAUTH_URL=https://podforger.com
NEXTAUTH_SECRET=<your-nextauth-secret>

# Email (use Brevo/SendGrid/etc.)
SMTP_HOST=smtp-relay.brevo.com
SMTP_PORT=587
SMTP_USER=<your-smtp-user>
SMTP_PASSWORD=<your-smtp-password>
SMTP_FROM=noreply@podforger.com

# Stripe
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...

# LLM Providers (optional - can use Ollama only)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
TAVILY_API_KEY=tvly-...
```

### 7.4 Configure Domains

In Dokploy **Domains** tab:

1. Add domain: `podforger.com` → Frontend service
2. Add domain: `www.podforger.com` → Frontend service
3. Add domain: `api.podforger.com` → Backend service
4. Enable **Generate SSL** for each

### 7.5 Deploy

1. Click **Deploy**
2. Monitor build logs
3. Wait for all services to become healthy

---

## Phase 8: Configure DNS (15 minutes)

In your domain registrar or Cloudflare DNS:

| Type | Name | Value | TTL |
|------|------|-------|-----|
| A | @ | YOUR_HETZNER_IP | Auto |
| A | www | YOUR_HETZNER_IP | Auto |
| A | api | YOUR_HETZNER_IP | Auto |
| AAAA | @ | YOUR_HETZNER_IPV6 | Auto |
| AAAA | www | YOUR_HETZNER_IPV6 | Auto |
| AAAA | api | YOUR_HETZNER_IPV6 | Auto |

Wait for DNS propagation (usually 5-15 minutes).

---

## Phase 9: Database Migration (15 minutes)

### 9.1 Run Migrations

In Dokploy, go to **Terminal** for the backend service:

```bash
# Run all migrations
alembic upgrade head

# Verify tables created
python -c "from app.core.database import engine; print('DB connected')"
```

### 9.2 Seed Initial Data

```bash
# Run seed scripts
python -m app.seeds
```

### 9.3 Create Admin User

```bash
python -m app.scripts.create_admin
```

---

## Phase 10: Configure Backups (15 minutes)

### 10.1 Enable Database Backups

In Dokploy dashboard:

1. Go to your **postgres** service
2. Click **Backups** tab
3. Configure:

| Field | Value |
|-------|-------|
| Destination | `cloudflare-r2` |
| Schedule | `0 2 * * *` (daily at 2 AM) |
| Retention | 30 days |

4. Click **Enable Backups**
5. Click **Run Backup Now** to test

### 10.2 Verify Backup

1. Check R2 bucket `podforger-backups`
2. You should see a `.gz` file with timestamp

---

## Phase 11: Verification Checklist (15 minutes)

### 11.1 Health Checks

```bash
# Frontend
curl -I https://podforger.com
# Should return 200 OK

# Backend API
curl https://api.podforger.com/health
# Should return {"status": "healthy"}

# Database health
curl https://api.podforger.com/health/db
# Should return {"status": "healthy", "database": "connected"}

# External services
curl https://api.podforger.com/health/services
# Should show TTS/Ollama connected via Tailscale
```

### 11.2 Functional Tests

1. [ ] Homepage loads with correct styling
2. [ ] User registration works
3. [ ] User login works
4. [ ] Can create a podcast
5. [ ] Episode generation triggers (check worker logs)
6. [ ] Audio files upload to R2
7. [ ] Audio playback works

### 11.3 Backup Verification

1. [ ] Database backup exists in R2
2. [ ] Can download backup file
3. [ ] Test restore (on separate test database)

---

## Maintenance Procedures

### Viewing Logs

In Dokploy dashboard:
- Go to service → **Logs** tab
- Or use terminal: `docker logs <container-id>`

### Updating Application

1. Push changes to Git repository
2. In Dokploy, click **Redeploy**
3. Dokploy pulls latest code and rebuilds

Or enable **Auto Deploy** for automatic deploys on push.

### Database Restore

1. In Dokploy, go to postgres service → **Backups**
2. Find backup to restore
3. Click **Restore**

Or manually:

```bash
# Download from R2
aws s3 cp s3://podforger-backups/backup.sql.gz ./backup.sql.gz \
  --endpoint-url https://<account-id>.r2.cloudflarestorage.com

# Decompress
gunzip backup.sql.gz

# Restore
docker exec -i <postgres-container> psql -U podforger < backup.sql
```

### Scaling Workers

Edit `docker-compose.dokploy.yml`:

```yaml
worker:
  deploy:
    replicas: 5  # Increase from 3
```

Then redeploy.

### Monitoring Resources

SSH to server:

```bash
# Overall system resources
htop

# Docker resources
docker stats

# Disk usage
df -h
```

---

## Troubleshooting

### Common Issues

| Problem | Solution |
|---------|----------|
| SSL not working | Wait for DNS propagation, check domain config in Dokploy |
| Database connection failed | Check POSTGRES_PASSWORD matches in all services |
| TTS not responding | Verify Tailscale is connected: `tailscale status` |
| R2 upload fails | Verify AWS credentials and bucket permissions |
| Build fails | Check Dockerfile.prod exists, review build logs |

### Emergency Rollback

1. In Dokploy, go to **Deployments** tab
2. Find previous successful deployment
3. Click **Rollback**

### Support Resources

- [Dokploy Docs](https://docs.dokploy.com)
- [Hetzner Cloud Docs](https://docs.hetzner.com/cloud)
- [Cloudflare R2 Docs](https://developers.cloudflare.com/r2)
- [Tailscale Docs](https://tailscale.com/kb)

---

## Cost Summary

| Service | Monthly Cost |
|---------|-------------|
| Hetzner CX33 | ~$6 |
| Cloudflare R2 (50GB + operations) | ~$1-2 |
| Tailscale | Free |
| Dokploy | Free |
| Let's Encrypt SSL | Free |
| **Total** | **~$7-8/month** |

Compare to:
- Vercel + Railway + managed DB: ~$50-100/month
- DigitalOcean App Platform: ~$50-75/month
- AWS/GCP equivalent: ~$100-200/month

**Savings: 80-95%**

---

## Security Checklist

- [x] SSH key-only authentication
- [x] Firewall configured (only 22, 80, 443)
- [x] SSL/TLS on all public endpoints
- [x] Secrets stored in Dokploy (not in code)
- [x] Tailscale for internal communication
- [x] Non-root Docker containers
- [x] Regular automated backups
- [ ] Enable Cloudflare proxy (optional, for DDoS protection)
- [ ] Set up monitoring alerts

---

## Next Steps After Deployment

1. **Security Audit**: Run security scan on production endpoints
2. **Performance Testing**: Load test with realistic traffic
3. **Monitoring Setup**: Configure alerts for downtime/errors
4. **Documentation**: Update team docs with production URLs
5. **Backup Testing**: Perform full restore drill

---

**Document Version**: 1.0
**Created**: 2025-12-31
**Author**: AI Assistant (Claude)
