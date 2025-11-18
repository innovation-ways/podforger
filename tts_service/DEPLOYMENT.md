# TTS Service Deployment Guide

## Prerequisites

- **GPU Server**: NVIDIA GPU with CUDA 12.1+ support
- **PostgreSQL**: Access to PodForger database
- **Docker**: Docker with NVIDIA runtime support
- **VibeVoice**: Models and voice files
- **VPN** (Production): Tailscale for secure database access

---

## Phase 14: Security Setup

### Step 1: Create Restricted Database User

Connect to PostgreSQL and execute:

```sql
-- Create restricted user for TTS service
CREATE USER tts_service WITH PASSWORD 'CHANGE_THIS_PASSWORD';

-- Grant connection to database
GRANT CONNECT ON DATABASE podforger TO tts_service;

-- Grant SELECT on reference tables (read-only)
GRANT SELECT ON podcasts TO tts_service;
GRANT SELECT ON episodes TO tts_service;
GRANT SELECT ON casters TO tts_service;

-- Grant SELECT and UPDATE on episode_segments (limited columns)
GRANT SELECT ON episode_segments TO tts_service;
GRANT UPDATE (
    status,
    processing_stage,
    progress_percent,
    retry_count,
    last_updated,
    audio_file_path,
    audio_duration_seconds,
    error_message
) ON episode_segments TO tts_service;

-- Grant UPDATE on episodes (for final audio)
GRANT UPDATE (
    status,
    audio_file_path,
    total_duration_seconds,
    final_audio_url,
    completed_at,
    error_message
) ON episodes TO tts_service;

-- NO DELETE permissions
-- NO INSERT permissions on episode_segments (backend creates them)
-- NO access to sensitive tables (users, api_keys, etc.)
```

### Step 2: Verify Permissions

```sql
-- Test as tts_service user
SET ROLE tts_service;

-- Should work
SELECT * FROM episode_segments WHERE status = 'pending' LIMIT 1;
UPDATE episode_segments SET status = 'generating' WHERE id = 1;

-- Should fail
DELETE FROM episode_segments WHERE id = 1;  -- Permission denied
INSERT INTO episode_segments (...) VALUES (...);  -- Permission denied
SELECT * FROM users;  -- Permission denied
```

### Step 3: Setup Tailscale VPN (Production Only)

**On Cloud VPS (PostgreSQL server):**

```bash
# Install Tailscale
curl -fsSL https://tailscale.com/install.sh | sh

# Start Tailscale
sudo tailscale up

# Get Tailscale IP
tailscale ip -4
# Example output: 100.64.1.5
```

**Configure PostgreSQL to accept Tailscale connections:**

```bash
# Edit postgresql.conf
sudo nano /etc/postgresql/15/main/postgresql.conf
```

Add Tailscale IP to listen_addresses:

```
listen_addresses = 'localhost,100.64.1.5'
```

Edit pg_hba.conf:

```bash
sudo nano /etc/postgresql/15/main/pg_hba.conf
```

Add line (replace 100.64.1.10 with GPU server Tailscale IP):

```
host    podforger    tts_service    100.64.1.10/32    scram-sha-256
```

Restart PostgreSQL:

```bash
sudo systemctl restart postgresql
```

**On GPU Server (TTS service):**

```bash
# Install Tailscale
curl -fsSL https://tailscale.com/install.sh | sh

# Start Tailscale
sudo tailscale up

# Get Tailscale IP
tailscale ip -4
# Example output: 100.64.1.10
```

### Step 4: Test VPN Connection

From GPU server:

```bash
# Test PostgreSQL connection via Tailscale
psql -h 100.64.1.5 -U tts_service -d podforger -c "SELECT 1"
```

Should connect successfully.

---

## Development Deployment

### Step 1: Setup Environment

```bash
cd tts_service

# Copy example env file
cp .env.example .env

# Edit .env with your values
nano .env
```

Update DATABASE_URL to use `host.docker.internal` for Docker to access host PostgreSQL:

```
DATABASE_URL=postgresql://tts_service:password@host.docker.internal:5432/podforger
```

### Step 2: Apply Database Migration

```bash
cd ../backend
alembic upgrade head
```

Verify new columns exist:

```bash
psql -d podforger -c "\d episode_segments"
```

Should see: `processing_stage`, `progress_percent`, `retry_count`, `last_updated`, `error_message`

### Step 3: Build and Run

```bash
cd ../tts_service

# Build Docker image
docker-compose build

# Start service
docker-compose up -d

# Watch logs
docker-compose logs -f tts-service
```

### Step 4: Test with Sample Segment

Insert test segment:

```sql
INSERT INTO episode_segments (
    episode_id, podcast_id, segment_type, sequence_number,
    script_content, participating_casters, status, created_at
) VALUES (
    1, 1, 'intro', 1,
    'Speaker 0: Welcome to our podcast!',
    '{"Speaker 1": 1}'::jsonb,
    'pending',
    NOW()
);
```

Watch TTS service logs:

```bash
docker-compose logs -f tts-service
```

Should see:
- `segment_polled`
- `status_updated_generating`
- `generating_audio`
- `audio_generated`
- `processing_audio`
- `storing_file`
- `segment_completed`

---

## Production Deployment

### Step 1: Prepare Environment

```bash
cd tts_service

# Create production env file
cp .env.example .env.production

# Edit with production values
nano .env.production
```

Update with Tailscale IPs and S3 credentials:

```
DATABASE_URL=postgresql://tts_service:SECURE_PASSWORD@100.64.1.5:5432/podforger
STORAGE_TYPE=s3
S3_ENDPOINT=https://s3.amazonaws.com
S3_ACCESS_KEY=your_access_key
S3_SECRET_KEY=your_secret_key
S3_BUCKET=podforger-audio
LOG_LEVEL=INFO
```

### Step 2: Deploy

```bash
# Build image
docker build -t podforger-tts:prod .

# Run with production config
docker-compose -f docker-compose.prod.yml --env-file .env.production up -d

# Check logs
docker-compose -f docker-compose.prod.yml logs -f tts-service
```

### Step 3: Monitor

```bash
# Check container status
docker ps | grep podforger-tts

# Check GPU usage
nvidia-smi

# Check database connections
psql -d podforger -c "
SELECT pid, usename, client_addr, state
FROM pg_stat_activity
WHERE usename = 'tts_service';
"

# Check for stuck segments
psql -d podforger -c "
SELECT id, episode_id, status, processing_stage, retry_count,
       EXTRACT(EPOCH FROM (NOW() - last_updated)) as seconds_since_update
FROM episode_segments
WHERE status = 'generating'
  AND last_updated < NOW() - INTERVAL '30 minutes';
"
```

### Step 4: Health Checks

Create monitoring script `/opt/tts_monitor.sh`:

```bash
#!/bin/bash
# TTS Service Health Monitor

# Check if container is running
if ! docker ps | grep -q podforger-tts; then
    echo "TTS service not running!" | mail -s "TTS Alert" admin@example.com
    docker-compose -f /path/to/docker-compose.prod.yml up -d
fi

# Check database connectivity
if ! docker exec podforger-tts python3 -c "
from tts_service.db.database import Database
import asyncio
db = Database('$DATABASE_URL')
asyncio.run(db.check_connection())
" 2>/dev/null; then
    echo "TTS cannot connect to database!" | mail -s "TTS Alert" admin@example.com
fi

# Check for stuck segments
STUCK_COUNT=$(psql -t podforger -c "
SELECT COUNT(*) FROM episode_segments
WHERE status = 'generating'
AND last_updated < NOW() - INTERVAL '30 minutes'
")

if [ "$STUCK_COUNT" -gt 0 ]; then
    echo "Found $STUCK_COUNT stuck segments!" | mail -s "TTS Alert" admin@example.com
fi
```

Add to crontab:

```bash
crontab -e
```

Add line:

```
*/5 * * * * /opt/tts_monitor.sh
```

---

## Troubleshooting

### Container won't start

```bash
# Check logs
docker logs podforger-tts

# Check GPU access
docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi

# Verify environment variables
docker exec podforger-tts env | grep DATABASE_URL
```

### Database connection fails

```bash
# Test from container
docker exec -it podforger-tts bash
psql -h 100.64.1.5 -U tts_service -d podforger

# Check Tailscale status
tailscale status

# Check PostgreSQL logs
sudo tail -f /var/log/postgresql/postgresql-15-main.log
```

### Segments stuck in 'generating'

```sql
-- Reset stuck segments to pending
UPDATE episode_segments
SET status = 'pending',
    retry_count = retry_count + 1,
    error_message = 'Manually reset from stuck state'
WHERE status = 'generating'
  AND last_updated < NOW() - INTERVAL '30 minutes';
```

### GPU out of memory

```bash
# Check GPU usage
nvidia-smi

# Restart container to free GPU memory
docker-compose restart tts-service
```

---

## Maintenance

### Restart Service

```bash
docker-compose restart tts-service
```

### Update Code

```bash
git pull
docker-compose build
docker-compose up -d
```

### View Logs

```bash
# Real-time logs
docker-compose logs -f tts-service

# Last 100 lines
docker-compose logs --tail=100 tts-service

# Save logs to file
docker-compose logs tts-service > tts_logs.txt
```

### Backup

No persistent data in TTS service container. Audio files are stored in:
- Development: `./output/` directory
- Production: S3 bucket

---

## Performance Tuning

### GPU Memory Optimization

If running multiple models or experiencing OOM:

Edit docker-compose.yml to limit GPU memory:

```yaml
environment:
  CUDA_VISIBLE_DEVICES: 0
  PYTORCH_CUDA_ALLOC_CONF: max_split_size_mb:512
```

### Database Connection Pooling

Adjust in config/settings.py if needed:

```python
self.pool = await asyncpg.create_pool(
    self.database_url,
    min_size=2,    # Minimum connections
    max_size=10,   # Maximum connections
    command_timeout=60,
)
```

### Worker Polling Interval

Adjust `POLL_INTERVAL_SECONDS` in .env:

```
# Faster polling (more CPU, lower latency)
POLL_INTERVAL_SECONDS=1

# Slower polling (less CPU, higher latency)
POLL_INTERVAL_SECONDS=10
```
