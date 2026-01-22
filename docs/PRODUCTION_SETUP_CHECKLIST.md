# PodForger Production Setup Checklist

**Purpose**: Step-by-step deployment guide for solo developer
**Created**: 2026-01-21
**Estimated Total Time**: 6-8 hours (can be split across days)

---

## Prerequisites Checklist

Before starting, ensure you have:

- [ ] Domain name with DNS access (e.g., `podforger.com`)
- [ ] Credit card for Hetzner (~$6/month)
- [ ] Cloudflare account (free tier)
- [ ] Tailscale account (free)
- [ ] Home server running with TTS services accessible
- [ ] Putty installed on your Windows machine
- [ ] DBeaver installed for database management
- [ ] Git repository with PodForger code (GitHub/GitLab)

---

## Phase 1: Generate Secrets (10 minutes)

Generate all secrets FIRST and save them in a secure location (password manager recommended).

### Task 1.1: Generate Passwords

Open PowerShell or use an online generator:

```powershell
# Option 1: PowerShell (run each line separately)
[Convert]::ToBase64String((1..32 | ForEach-Object { Get-Random -Maximum 256 }) -as [byte[]])

# Option 2: Use https://generate-secret.vercel.app/32
```

Generate and save these values:

| Secret | Value | Notes |
|--------|-------|-------|
| `POSTGRES_PASSWORD` | __________________ | Database password |
| `SECRET_KEY` | __________________ | FastAPI secret |
| `NEXTAUTH_SECRET` | __________________ | NextAuth.js secret |

### Task 1.2: Gather Existing API Keys

Collect these from your current setup:

| Key | Value | Source |
|-----|-------|--------|
| `STRIPE_SECRET_KEY` | sk_live_... | Stripe Dashboard |
| `STRIPE_WEBHOOK_SECRET` | whsec_... | Stripe Webhooks |
| `OPENAI_API_KEY` | sk-... | OpenAI (if using) |
| `ANTHROPIC_API_KEY` | sk-ant-... | Anthropic (if using) |
| `TAVILY_API_KEY` | tvly-... | Tavily Dashboard |
| `LANGFUSE_PUBLIC_KEY` | pk-... | Langfuse (home server) |
| `LANGFUSE_SECRET_KEY` | sk-... | Langfuse (home server) |

---

## Phase 2: Create Hetzner VPS (15 minutes)

### Task 2.1: Create Hetzner Account

1. [ ] Go to https://www.hetzner.com/cloud
2. [ ] Click "Register" and create account
3. [ ] Add payment method (credit card)
4. [ ] Verify email

### Task 2.2: Generate SSH Key (if you don't have one)

In Putty Key Generator (PuTTYgen):

1. [ ] Open PuTTYgen (comes with Putty)
2. [ ] Click "Generate" and move mouse randomly
3. [ ] Save private key as `podforger-prod.ppk` (keep this safe!)
4. [ ] Copy the public key text from the top box (starts with `ssh-rsa`)

### Task 2.3: Create Server

1. [ ] In Hetzner Cloud Console, click **Add Server**
2. [ ] Configure:

| Setting | Value |
|---------|-------|
| Location | Choose closest to your users (eu-central recommended) |
| Image | Ubuntu 24.04 |
| Type | **CX33** (4 vCPU, 8 GB RAM, 80 GB SSD) |
| Networking | Enable IPv4 ✓, Enable IPv6 ✓ |
| SSH Key | Paste your public key from step 2.2 |
| Name | `podforger-prod` |

3. [ ] Click **Create & Buy Now** (~€5.77/month)
4. [ ] Note the IP address: `_______________`

### Task 2.4: Configure Firewall

1. [ ] Go to **Firewalls** → **Create Firewall**
2. [ ] Name: `podforger-firewall`
3. [ ] Add inbound rules:

| Protocol | Port | Source | Description |
|----------|------|--------|-------------|
| TCP | 22 | Any | SSH |
| TCP | 80 | Any | HTTP |
| TCP | 443 | Any | HTTPS |
| TCP | 3000 | Your IP only | Dokploy UI |
| TCP | 3001 | Your IP only | Uptime Kuma |

4. [ ] Apply firewall to `podforger-prod` server

### Task 2.5: Test SSH Connection

1. [ ] Open Putty
2. [ ] Configure:
   - Host Name: `YOUR_SERVER_IP`
   - Port: 22
   - Connection → SSH → Auth → Credentials: Browse to your `.ppk` file
3. [ ] Save session as "PodForger-Prod"
4. [ ] Click "Open"
5. [ ] Login as: `root`
6. [ ] Verify you see the Ubuntu welcome message

---

## Phase 3: Initial Server Setup (20 minutes)

Run these commands via Putty SSH session.

### Task 3.1: Update System

```bash
apt update && apt upgrade -y
```

### Task 3.2: Install Essential Packages

```bash
apt install -y curl git htop
```

### Task 3.3: Create Non-Root User (Security Best Practice)

```bash
# Create user
adduser podforger
# Follow prompts, set a password

# Add to sudo group
usermod -aG sudo podforger

# Copy SSH key to new user
mkdir -p /home/podforger/.ssh
cp ~/.ssh/authorized_keys /home/podforger/.ssh/
chown -R podforger:podforger /home/podforger/.ssh
chmod 700 /home/podforger/.ssh
chmod 600 /home/podforger/.ssh/authorized_keys
```

### Task 3.4: Configure SSH for Key-Only Auth (Security)

```bash
# Edit SSH config
nano /etc/ssh/sshd_config
```

Find and change these lines:
```
PasswordAuthentication no
PermitRootLogin prohibit-password
```

Save (Ctrl+O, Enter, Ctrl+X) and restart SSH:
```bash
systemctl restart sshd
```

**Important**: Keep your current Putty session open! Test new connection in a separate Putty window before closing.

---

## Phase 4: Install Tailscale (10 minutes)

### Task 4.1: Install Tailscale on VPS

```bash
# Install
curl -fsSL https://tailscale.com/install.sh | sh

# Authenticate (will give you a URL to visit)
sudo tailscale up

# Get your Tailscale IP
tailscale ip -4
```

Note your VPS Tailscale IP: `100.___.___.___`

### Task 4.2: Verify Home Server Connection

```bash
# Ping your home server (use your home server's Tailscale IP)
ping 100.x.x.x  # Replace with your home server's Tailscale IP

# Test TTS service
curl http://100.x.x.x:5055/health

# Test Ollama
curl http://100.x.x.x:11434/api/tags
```

All should respond successfully. If not, check:
- Home server Tailscale is running
- Home server services are running
- Firewall on home server allows Tailscale subnet

---

## Phase 5: Install Dokploy (10 minutes)

### Task 5.1: Install Dokploy

```bash
curl -sSL https://dokploy.com/install.sh | sh
```

This installs Docker, Docker Compose, and Dokploy automatically.

### Task 5.2: Access Dokploy Dashboard

1. [ ] Open browser: `http://YOUR_SERVER_IP:3000`
2. [ ] Create admin account (use strong password, save it!)
3. [ ] Complete setup wizard

### Task 5.3: Configure Server Domain (Optional but Recommended)

In Dokploy dashboard:
1. [ ] Go to **Settings** → **Server**
2. [ ] Set Server Domain: `dokploy.yourdomain.com`
3. [ ] This enables SSL for the Dokploy dashboard itself

---

## Phase 6: Install Uptime Kuma (15 minutes)

### Task 6.1: Create Uptime Kuma via Dokploy

1. [ ] In Dokploy, go to **Projects** → **Create Project**
2. [ ] Name: `monitoring`
3. [ ] Click **Add Service** → **Docker** → **Docker Image**
4. [ ] Configure:

| Field | Value |
|-------|-------|
| Name | `uptime-kuma` |
| Image | `louislam/uptime-kuma:1` |

5. [ ] Click **Deploy**

### Task 6.2: Configure Port Mapping

1. [ ] Go to the uptime-kuma service → **Ports** tab
2. [ ] Add: Host Port `3001` → Container Port `3001`
3. [ ] Redeploy

### Task 6.3: Configure Uptime Kuma

1. [ ] Open browser: `http://YOUR_SERVER_IP:3001`
2. [ ] Create admin account
3. [ ] Add monitors:

| Monitor | Type | URL/Host |
|---------|------|----------|
| PodForger Frontend | HTTP(s) | `https://podforger.com` (add after DNS setup) |
| PodForger API | HTTP(s) | `https://api.podforger.com/health` |
| Home TTS Service | HTTP(s) | `http://100.x.x.x:5055/health` (Tailscale IP) |

4. [ ] Configure notifications (email, Discord, etc.)

---

## Phase 7: Setup Cloudflare R2 (20 minutes)

### Task 7.1: Create Cloudflare Account

1. [ ] Go to https://dash.cloudflare.com/sign-up
2. [ ] Create free account
3. [ ] Optionally add your domain for CDN benefits

### Task 7.2: Create R2 Buckets

1. [ ] In Cloudflare dashboard, go to **R2 Object Storage**
2. [ ] Click **Create bucket**
3. [ ] Create two buckets:

| Bucket Name | Purpose |
|-------------|---------|
| `podforger-audio` | Episode audio files |
| `podforger-backups` | Database backups |

### Task 7.3: Generate API Token

1. [ ] Go to **R2** → **Manage R2 API Tokens**
2. [ ] Click **Create API Token**
3. [ ] Configure:
   - Permissions: **Object Read & Write**
   - Specify buckets: `podforger-audio`, `podforger-backups`
4. [ ] Save credentials:

| Field | Value |
|-------|-------|
| Account ID | __________________ |
| Access Key ID | __________________ |
| Secret Access Key | __________________ |
| Endpoint | `https://ACCOUNT_ID.r2.cloudflarestorage.com` |

### Task 7.4: Enable Public Access for Audio Bucket

1. [ ] Go to bucket `podforger-audio` → **Settings**
2. [ ] Enable **Public Access** (or connect custom domain)
3. [ ] Note public URL: `https://pub-xxx.r2.dev`

### Task 7.5: Configure Dokploy Backup Destination

In Dokploy dashboard:
1. [ ] Go to **Settings** → **S3 Destinations**
2. [ ] Click **Add Destination**
3. [ ] Configure:

| Field | Value |
|-------|-------|
| Name | `cloudflare-r2` |
| Endpoint | `https://ACCOUNT_ID.r2.cloudflarestorage.com` |
| Bucket | `podforger-backups` |
| Access Key | Your R2 Access Key ID |
| Secret Key | Your R2 Secret Access Key |
| Region | `auto` |

4. [ ] Click **Test Connection**
5. [ ] Save

---

## Phase 8: Deploy PodForger Application (45 minutes)

### Task 8.1: Prepare Production Docker Compose

Ensure your repository has `docker-compose.dokploy.yml` (check if it exists, if not create based on PRODUCTION_DEPLOYMENT_GUIDE.md).

### Task 8.2: Create Project in Dokploy

1. [ ] In Dokploy, go to **Projects** → **Create Project**
2. [ ] Name: `podforger`

### Task 8.3: Add Compose Service

1. [ ] Click **Add Service** → **Compose**
2. [ ] Configure:

| Field | Value |
|-------|-------|
| Source | Git Repository |
| Repository URL | Your GitHub/GitLab URL |
| Branch | `main` |
| Build Path | `/` |
| Compose File | `docker-compose.dokploy.yml` |

### Task 8.4: Configure Environment Variables

Go to **Environment** tab and add ALL of these:

```bash
# Database
POSTGRES_DB=podforger
POSTGRES_USER=podforger
POSTGRES_PASSWORD=<your-generated-password>

# Backend Security
SECRET_KEY=<your-generated-secret>
ALLOWED_HOSTS=api.podforger.com,podforger.com
CORS_ORIGINS=https://podforger.com,https://www.podforger.com

# Home Server Services (Use YOUR Tailscale IPs)
OLLAMA_URL=http://100.x.x.x:11434
AUDIO_API_URL=http://100.x.x.x:5055
TRAFILATURA_API_URL=http://100.x.x.x:3002
LANGFUSE_URL=http://100.x.x.x:3001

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

# Email (Configure with your SMTP provider)
SMTP_HOST=smtp-relay.brevo.com
SMTP_PORT=587
SMTP_USER=<your-smtp-user>
SMTP_PASSWORD=<your-smtp-password>
SMTP_FROM=noreply@podforger.com

# Stripe
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...

# LLM Providers
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
TAVILY_API_KEY=tvly-...
```

### Task 8.5: Configure Domains

In Dokploy **Domains** tab:

1. [ ] Add domain: `podforger.com` → Frontend service
2. [ ] Add domain: `www.podforger.com` → Frontend service
3. [ ] Add domain: `api.podforger.com` → Backend service
4. [ ] Enable **Generate SSL** for each

### Task 8.6: Deploy

1. [ ] Click **Deploy**
2. [ ] Monitor build logs for errors
3. [ ] Wait for all services to show "Running"

---

## Phase 9: Configure DNS (15 minutes)

### Task 9.1: Add DNS Records

In your domain registrar or Cloudflare DNS:

| Type | Name | Value | TTL |
|------|------|-------|-----|
| A | @ | YOUR_HETZNER_IP | Auto |
| A | www | YOUR_HETZNER_IP | Auto |
| A | api | YOUR_HETZNER_IP | Auto |
| AAAA | @ | YOUR_HETZNER_IPV6 | Auto |
| AAAA | www | YOUR_HETZNER_IPV6 | Auto |
| AAAA | api | YOUR_HETZNER_IPV6 | Auto |

### Task 9.2: Wait for Propagation

DNS changes take 5-15 minutes. Check with:
```bash
# From your PC
nslookup podforger.com
nslookup api.podforger.com
```

---

## Phase 10: Database Setup (20 minutes)

### Task 10.1: Run Migrations

In Dokploy, go to backend service → **Terminal**:

```bash
# Run all migrations
alembic upgrade head

# Verify
python -c "from app.core.database import engine; print('DB connected')"
```

### Task 10.2: Seed Initial Data

```bash
python -m app.seeds
```

### Task 10.3: Create Admin User

```bash
python -m app.scripts.create_admin
```

Follow prompts to set admin email and password.

### Task 10.4: Configure Automatic Backups

In Dokploy:
1. [ ] Go to postgres service → **Backups** tab
2. [ ] Configure:

| Field | Value |
|-------|-------|
| Destination | `cloudflare-r2` |
| Schedule | `0 2 * * *` (daily at 2 AM) |
| Retention | 30 days |

3. [ ] Click **Enable Backups**
4. [ ] Click **Run Backup Now** to test

### Task 10.5: Verify Backup

1. [ ] Check R2 bucket `podforger-backups`
2. [ ] Confirm `.gz` file exists with current timestamp

---

## Phase 11: Setup DBeaver Connection (15 minutes)

### Task 11.1: Create SSH Tunnel in Putty

1. [ ] Open Putty
2. [ ] Load your "PodForger-Prod" saved session
3. [ ] Go to **Connection** → **SSH** → **Tunnels**
4. [ ] Add tunnel:
   - Source port: `54320`
   - Destination: `localhost:5432`
   - Click **Add**
5. [ ] Go back to **Session**, click **Save**
6. [ ] Click **Open** to connect (keep this window open while using DBeaver)

### Task 11.2: Configure DBeaver Connection

1. [ ] Open DBeaver
2. [ ] Click **New Database Connection**
3. [ ] Select **PostgreSQL**
4. [ ] Configure **Main** tab:

| Field | Value |
|-------|-------|
| Host | `localhost` |
| Port | `54320` |
| Database | `podforger` |
| Username | `podforger` |
| Password | Your POSTGRES_PASSWORD |

5. [ ] Click **Test Connection**
6. [ ] Save as "PodForger Production"

**Important**: The SSH tunnel (Putty) must be connected before DBeaver can connect!

---

## Phase 12: Final Verification (20 minutes)

### Task 12.1: Health Checks

```bash
# From your PC or via curl
curl -I https://podforger.com
# Should return 200 OK

curl https://api.podforger.com/health
# Should return {"status": "healthy"}

curl https://api.podforger.com/health/db
# Should return {"status": "healthy", "database": "connected"}
```

### Task 12.2: Functional Tests

- [ ] Homepage loads with correct styling
- [ ] User registration works
- [ ] User login works
- [ ] Can create a podcast via wizard
- [ ] Episode generation triggers (check worker logs in Dokploy)
- [ ] Audio files appear in R2 bucket
- [ ] Audio playback works in browser

### Task 12.3: Backup Verification

- [ ] Database backup exists in R2 `podforger-backups` bucket
- [ ] Can download backup file
- [ ] Backup file size is reasonable (not 0 bytes)

### Task 12.4: Monitoring Verification

- [ ] Uptime Kuma shows all monitors as "Up"
- [ ] Test alert by temporarily stopping a service

---

## Phase 13: Stripe Webhook Configuration (10 minutes)

### Task 13.1: Update Stripe Webhook Endpoint

1. [ ] Go to Stripe Dashboard → Developers → Webhooks
2. [ ] Update endpoint URL to: `https://api.podforger.com/webhooks/stripe`
3. [ ] Ensure these events are selected:
   - `customer.subscription.created`
   - `customer.subscription.updated`
   - `customer.subscription.deleted`
   - `invoice.payment_succeeded`
   - `invoice.payment_failed`
4. [ ] Copy new webhook secret and update in Dokploy environment variables

### Task 13.2: Test Webhook

1. [ ] In Stripe, click "Send test webhook"
2. [ ] Verify it succeeds (check Dokploy backend logs)

---

## Post-Launch Daily Management

### Your Management Workflow

| Task | Tool | Access |
|------|------|--------|
| Deploy updates | Dokploy Web UI | `http://YOUR_IP:3000` |
| View logs | Dokploy Web UI | Service → Logs tab |
| Monitor uptime | Uptime Kuma | `http://YOUR_IP:3001` |
| Database queries | DBeaver | Via SSH tunnel |
| Server shell | Putty | SSH to server |

### Routine Maintenance Schedule

| Frequency | Task |
|-----------|------|
| Daily | Check Uptime Kuma dashboard |
| Weekly | Review Dokploy logs for errors |
| Weekly | Check R2 storage usage |
| Monthly | Verify backup restore works |
| Monthly | Update server packages (`apt update && apt upgrade`) |

---

## Troubleshooting Quick Reference

| Problem | Solution |
|---------|----------|
| SSL not working | Wait for DNS propagation, redeploy in Dokploy |
| Database connection failed | Check POSTGRES_PASSWORD matches everywhere |
| TTS not responding | Check Tailscale: `tailscale status` |
| R2 upload fails | Verify AWS credentials and bucket permissions |
| Build fails | Check Dockerfile exists, review build logs |
| DBeaver can't connect | Ensure Putty SSH tunnel is connected first |

### Emergency Rollback

1. In Dokploy, go to **Deployments** tab
2. Find previous successful deployment
3. Click **Rollback**

---

## Security Checklist

- [x] SSH key-only authentication
- [x] Firewall configured (ports 22, 80, 443 only public)
- [x] Dokploy/Uptime Kuma restricted to your IP
- [x] SSL/TLS on all public endpoints
- [x] Secrets stored in Dokploy (not in code)
- [x] Tailscale for internal communication
- [x] Regular automated backups
- [ ] Consider Cloudflare proxy for DDoS protection (optional)

---

## Cost Summary

| Service | Monthly Cost |
|---------|-------------|
| Hetzner CX33 | ~€5.77 (~$6) |
| Cloudflare R2 | ~$1-2 |
| Tailscale | Free |
| Dokploy | Free |
| Uptime Kuma | Free |
| Let's Encrypt SSL | Free |
| **Total** | **~$7-8/month** |

---

**Document Version**: 1.0
**Created**: 2026-01-21
**Author**: AI Assistant (Claude)
