# VPN Setup for Production Deployment

This document describes how to set up Tailscale VPN for secure communication between the TTS service and the main backend over a private network.

## Overview

**Tailscale** is used to create a secure mesh VPN between:
- **Main Backend** (port 8000) - Orchestrates podcast generation
- **TTS Service** (port 8001) - Generates audio segments
- **PostgreSQL Database** (port 5432) - Shared database

All services communicate over Tailscale's private network without exposing ports publicly.

---

## Installation

### 1. Install Tailscale on All Hosts

**Ubuntu/Debian**:
```bash
curl -fsSL https://tailscale.com/install.sh | sh
```

**Docker (for containerized services)**:
```bash
# Use tailscale/tailscale image in docker-compose
# See docker-compose.prod.yml for configuration
```

### 2. Authenticate and Connect

```bash
# Start Tailscale and authenticate
sudo tailscale up

# Follow the URL to authenticate with your Tailscale account
# Tailscale will assign a private IP address (e.g., 100.x.x.x)
```

### 3. Verify Connection

```bash
# Check Tailscale status
tailscale status

# Output example:
# 100.101.102.103  backend-server     myuser@     linux   -
# 100.101.102.104  tts-service        myuser@     linux   -
# 100.101.102.105  database-server    myuser@     linux   -

# Test connectivity
ping 100.101.102.104  # TTS service IP
```

---

## Configuration

### Main Backend Configuration

Update `.env.production` in the main backend:

```bash
# TTS Service (Tailscale private IP)
TTS_SERVICE_URL=http://100.101.102.104:8001

# Database (Tailscale private IP or localhost if co-located)
DATABASE_URL=postgresql+asyncpg://tts_service_user:PASSWORD@100.101.102.105:5432/podforger
```

### TTS Service Configuration

Update `tts_service/.env` file:

```bash
# Database connection (Tailscale private IP)
DATABASE_URL=postgresql+asyncpg://tts_service_user:PASSWORD@100.101.102.105:5432/podforger

# Storage configuration (shared NFS or S3)
STORAGE_TYPE=s3  # or nfs
STORAGE_BASE_PATH=/shared-storage
```

### PostgreSQL Configuration

Edit `/etc/postgresql/15/main/pg_hba.conf`:

```conf
# Allow connections from Tailscale network (100.64.0.0/10)
host    podforger    tts_service_user    100.64.0.0/10    scram-sha-256
host    podforger    backend_user        100.64.0.0/10    scram-sha-256
```

Restart PostgreSQL:
```bash
sudo systemctl restart postgresql
```

---

## Docker Compose Integration

For containerized deployments, use the `tailscale/tailscale` sidecar:

**docker-compose.prod.yml** (TTS service):
```yaml
services:
  tts-worker:
    image: podforger/tts-service:latest
    network_mode: service:tailscale
    depends_on:
      - tailscale
    environment:
      - DATABASE_URL=postgresql+asyncpg://tts_service_user:${TTS_DB_PASSWORD}@${DB_TAILSCALE_IP}:5432/podforger

  tailscale:
    image: tailscale/tailscale:latest
    container_name: tts-tailscale
    hostname: tts-service
    volumes:
      - tailscale-state:/var/lib/tailscale
      - /dev/net/tun:/dev/net/tun
    cap_add:
      - NET_ADMIN
      - SYS_MODULE
    environment:
      - TS_AUTHKEY=${TAILSCALE_AUTH_KEY}
      - TS_STATE_DIR=/var/lib/tailscale
      - TS_EXTRA_ARGS=--advertise-tags=tag:tts-service
    restart: unless-stopped

volumes:
  tailscale-state:
```

---

## Security Best Practices

### 1. Use Access Control Lists (ACLs)

Create a Tailscale ACL policy in the admin console:

```json
{
  "tagOwners": {
    "tag:backend": ["autogroup:admin"],
    "tag:tts-service": ["autogroup:admin"],
    "tag:database": ["autogroup:admin"]
  },
  "acls": [
    {
      "action": "accept",
      "src": ["tag:backend"],
      "dst": ["tag:tts-service:8001", "tag:database:5432"]
    },
    {
      "action": "accept",
      "src": ["tag:tts-service"],
      "dst": ["tag:database:5432"]
    }
  ]
}
```

### 2. Enable MagicDNS

Tailscale provides automatic DNS resolution:

```bash
# Instead of IPs, use hostnames
TTS_SERVICE_URL=http://tts-service:8001
DATABASE_URL=postgresql+asyncpg://tts_service_user:PASSWORD@database-server:5432/podforger
```

### 3. Rotate Auth Keys

Generate ephemeral auth keys for containers:

```bash
# In Tailscale admin console: Settings → Keys → Generate auth key
# Enable "Ephemeral" and "Reusable" options
# Set expiration to 90 days

# Add to .env.production
TAILSCALE_AUTH_KEY=tskey-auth-xxxxxxxxxxxxx
```

### 4. Monitor Connections

```bash
# View active connections
tailscale status

# View network activity logs
sudo journalctl -u tailscaled -f

# Check for unauthorized connections
tailscale netcheck
```

---

## Troubleshooting

### Connection Refused Errors

**Problem**: `connection refused` when TTS service tries to reach database

**Solution**:
1. Verify Tailscale is running on both hosts:
   ```bash
   tailscale status
   ```

2. Test connectivity:
   ```bash
   # From TTS service host
   telnet <database-tailscale-ip> 5432
   ```

3. Check firewall rules:
   ```bash
   sudo ufw status
   # Ensure Tailscale interface (tailscale0) is allowed
   sudo ufw allow in on tailscale0
   ```

### Authentication Failures

**Problem**: Tailscale containers fail to authenticate

**Solution**:
1. Generate a new auth key in Tailscale admin console
2. Update `TAILSCALE_AUTH_KEY` in `.env.production`
3. Restart containers:
   ```bash
   docker-compose -f docker-compose.prod.yml restart tailscale
   ```

### DNS Resolution Issues

**Problem**: Hostnames not resolving (e.g., `tts-service` not found)

**Solution**:
1. Enable MagicDNS in Tailscale admin console: Settings → DNS → MagicDNS
2. Restart Tailscale:
   ```bash
   sudo systemctl restart tailscaled
   ```
3. Verify DNS:
   ```bash
   tailscale status --json | jq '.MagicDNSSuffix'
   ```

---

## High Availability Setup

For production HA deployments:

### Load Balancing

Use Tailscale subnet routing for multiple TTS workers:

```bash
# On TTS worker 1
sudo tailscale up --advertise-routes=10.0.1.0/24 --accept-routes

# On TTS worker 2
sudo tailscale up --advertise-routes=10.0.2.0/24 --accept-routes
```

Backend load balances across workers:
```python
TTS_SERVICE_URLS = [
    "http://tts-worker-1:8001",
    "http://tts-worker-2:8001",
    "http://tts-worker-3:8001",
]
```

### Failover Configuration

Use health checks with automatic failover:

```python
# backend/app/services/tts_client.py
async def get_healthy_tts_service():
    for url in TTS_SERVICE_URLS:
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{url}/health", timeout=5.0)
                if response.status_code == 200:
                    return url
        except httpx.RequestError:
            continue
    raise Exception("No healthy TTS services available")
```

---

## References

- **Tailscale Documentation**: https://tailscale.com/kb/
- **Tailscale Docker Guide**: https://tailscale.com/kb/1282/docker/
- **ACL Documentation**: https://tailscale.com/kb/1018/acls/
- **MagicDNS**: https://tailscale.com/kb/1081/magicdns/

---

## Production Checklist

Before deploying to production:

- [ ] Tailscale installed on all hosts (backend, TTS service, database)
- [ ] Auth keys generated (ephemeral, 90-day expiration)
- [ ] ACLs configured for service-to-service communication
- [ ] MagicDNS enabled for hostname resolution
- [ ] PostgreSQL `pg_hba.conf` updated for Tailscale network
- [ ] Environment variables updated with Tailscale IPs/hostnames
- [ ] Firewall rules allow Tailscale traffic
- [ ] Health check endpoints configured
- [ ] Connection tests passed (ping, telnet, psql)
- [ ] Monitoring enabled (tailscale status, logs)

---

**Document Version**: 1.0
**Last Updated**: 2025-10-29
**Maintained By**: DevOps Team
