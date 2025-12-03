# Backup & Disaster Recovery Guide

**Version**: 1.0
**Last Updated**: 2025-12-03
**Purpose**: Comprehensive guide to backup strategies and disaster recovery procedures for PodForger production environment

---

## Table of Contents

1. [Philosophy & Principles](#philosophy--principles)
2. [Backup Strategy Overview](#backup-strategy-overview)
3. [Database Backups](#database-backups)
4. [Audio File Storage](#audio-file-storage)
5. [Application Code & Configuration](#application-code--configuration)
6. [Secrets Management](#secrets-management)
7. [Disaster Recovery Scenarios](#disaster-recovery-scenarios)
8. [Testing & Validation](#testing--validation)
9. [Cost Analysis](#cost-analysis)
10. [Monitoring & Alerts](#monitoring--alerts)

---

## Philosophy & Principles

### The 3-2-1 Rule

**What**: The industry-standard backup strategy for critical data

**Principle**:
- **3** copies of your data (1 primary + 2 backups)
- **2** different storage media/types
- **1** offsite backup

**Why This Matters**:
- **Protection against hardware failure**: If one disk fails, you have 2 more copies
- **Protection against ransomware**: Offsite backup can't be encrypted by local malware
- **Protection against natural disaster**: If your datacenter burns down, offsite backup survives

**PodForger Implementation**:
1. **Primary**: PostgreSQL database on Hetzner VPS (production data)
2. **Backup #1**: Daily pg_dump files on same VPS (local copy for fast restore)
3. **Backup #2**: Daily pg_dump files uploaded to Cloudflare R2 (offsite, different provider)

---

### Recovery Time Objective (RTO)

**What**: Maximum acceptable downtime after a disaster

**Why It Matters**:
- Defines how quickly you need to restore service
- Determines backup strategy complexity and cost
- Sets expectations for users during outages

**PodForger RTOs**:
- **Database corruption**: 10-30 minutes (restore from backup)
- **VPS failure**: 30-60 minutes (redeploy infrastructure + restore data)
- **Home server down**: 15 minutes (TTS queue continues, no data loss)
- **Total infrastructure loss**: 2-4 hours (rebuild everything from scratch)

**Why These Numbers**:
- Small user base initially = lower expectations
- Not mission-critical service (podcasts can wait)
- Manual recovery acceptable vs expensive auto-failover
- Can scale to faster RTO as business grows

---

### Recovery Point Objective (RPO)

**What**: Maximum acceptable data loss after a disaster

**Why It Matters**:
- Defines backup frequency (hourly, daily, weekly)
- Balances cost vs risk
- Sets user expectations for data recovery

**PodForger RPOs**:
- **Database**: 24 hours (daily backups)
- **Audio files**: 0 hours (immutable, S3 redundancy)
- **Application code**: 0 hours (Git version control)
- **User-generated content**: 24 hours (part of database)

**Why 24-Hour RPO for Database**:
- Low-frequency changes (podcasts created daily, not hourly)
- Cost of hourly backups not justified for early stage
- Users can regenerate podcasts if needed (LLM-generated, not irreplaceable)
- Can scale to hourly backups when revenue justifies cost

---

### Backup Retention Policy

**What**: How long to keep backups before deletion

**Why It Matters**:
- Protects against delayed discovery of corruption
- Balances storage cost vs recovery options
- Enables "time travel" to restore from specific date

**PodForger Retention**:
- **Daily backups**: Keep 7 most recent (1 week)
- **Weekly backups**: Keep 4 most recent (1 month)
- **Monthly backups**: Keep 12 most recent (1 year)

**Why This Policy**:
- **7 daily**: Catches issues discovered within a week (most common)
- **4 weekly**: Enables recovery from issues discovered within a month
- **12 monthly**: Legal/compliance requirement, enables year-over-year analysis
- **Total storage**: ~23 backups x 100MB avg = 2.3GB (~$0.35/month on R2)

**Example Timeline**:
```
Day 1:  backup-20250101.sql.gz (daily)
Day 2:  backup-20250102.sql.gz (daily)
Day 7:  backup-20250107.sql.gz (daily + weekly)
Day 8:  backup-20250108.sql.gz (daily), backup-20250101.sql.gz deleted
Day 14: backup-20250114.sql.gz (daily + weekly)
Day 30: backup-20250130.sql.gz (daily + weekly + monthly)
```

---

## Backup Strategy Overview

### Data Classification

| Data Type | Criticality | Changeability | Backup Strategy |
|-----------|-------------|---------------|-----------------|
| Database | HIGH | Daily | Daily pg_dump to R2 |
| Audio files | MEDIUM | Immutable | S3 redundancy only |
| Application code | HIGH | Per commit | Git (GitHub) |
| Environment variables | CRITICAL | Rare | Encrypted .env backups |
| Docker images | MEDIUM | Per deploy | Docker Hub / GitHub Registry |
| TTS models | LOW | Monthly | Re-download if lost |
| User uploads (covers) | MEDIUM | Rare | R2 versioning |

**Criticality**:
- **CRITICAL**: Cannot operate without, immediate restore required
- **HIGH**: Core functionality broken, restore within hours
- **MEDIUM**: Degraded experience, restore within days
- **LOW**: Inconvenience only, can rebuild or re-download

**Changeability**:
- **Per commit**: Backed up automatically via Git
- **Daily**: Changes frequently, daily backup needed
- **Rare**: Changes monthly or less, manual backup acceptable
- **Immutable**: Never changes after creation, no backup needed (S3 handles redundancy)

---

### Backup Locations

| Location | Type | Provider | Cost | Access Time | Redundancy |
|----------|------|----------|------|-------------|------------|
| Hetzner VPS | Local disk | Hetzner | Included | Instant | None |
| Cloudflare R2 | Object storage | Cloudflare | $0.015/GB | 2-5 sec | Multi-region |
| GitHub | Git repo | Microsoft | Free | 1-2 sec | Multi-region |
| Password Manager | Encrypted | 1Password | $5/month | Manual | Multi-region |

**Why Multiple Locations**:
- **Hetzner VPS**: Fast local restore (seconds), but no redundancy
- **Cloudflare R2**: Offsite, different provider, survives VPS loss
- **GitHub**: Industry standard for code, integrated with deployment
- **Password Manager**: Secure storage for secrets, accessible anywhere

**Geographic Distribution**:
- **Hetzner**: Germany (Falkenstein datacenter)
- **Cloudflare R2**: Multi-region (automatic geo-replication)
- **GitHub**: Multi-region (global CDN)

This distribution protects against single datacenter failure, provider outage, or regional disaster.

---

## Database Backups

### Why Database Backups Are Critical

**What's in the Database**:
- User accounts and authentication data
- Podcast configurations (casters, content areas, schedules)
- Episode metadata (titles, descriptions, segment timings)
- Billing and subscription data (Stripe customer IDs, tier info)
- TTS job queue (job status, progress tracking)
- Usage tracking and quotas
- Audit logs and security incidents

**Impact of Data Loss**:
- Users lose all podcasts and episodes (HIGH impact)
- Cannot recreate billing history (CRITICAL impact)
- Security audit trail lost (compliance issue)
- Users must re-register and re-configure everything

**Why This Can't Be Regenerated**:
- User preferences and customizations are unique
- Billing history required for financial records and taxes
- Audit logs required for security compliance
- Episode metadata (published dates, view counts) cannot be recreated

---

### Daily Backup Strategy

**Approach**: `pg_dump` to compressed SQL file, upload to R2

**Why pg_dump**:
- **Simple**: Standard PostgreSQL tool, well-documented
- **Portable**: SQL file can be restored to any PostgreSQL version
- **Complete**: Captures all data, schema, and sequences
- **Compressed**: gzip reduces size by 80-90% (100MB → 10-20MB)
- **Consistent**: Snapshot at a point in time (ACID guarantees)

**Why Not Continuous Backups (WAL Archiving)**:
- **Complexity**: Requires WAL configuration, basebackup, PITR setup
- **Cost**: Continuous archiving generates 10-100x more data
- **Overkill**: 24-hour RPO acceptable for early stage
- **Can Upgrade Later**: When revenue justifies cost and complexity

**Backup Script** (`/home/deploy/scripts/backup-db.sh`):
```bash
#!/bin/bash
set -e  # Exit on error

# Configuration
DATE=$(date +%Y%m%d)
BACKUP_DIR="/home/deploy/backups"
BACKUP_FILE="podforger-db-${DATE}.sql.gz"
R2_BUCKET="podforger-backups-prod"
R2_ENDPOINT="https://<account-id>.r2.cloudflarestorage.com"

# Create backup directory if not exists
mkdir -p ${BACKUP_DIR}

# Dump database (compressed)
echo "[$(date)] Starting database backup..."
docker compose exec -T postgres pg_dump -U podforger podforger | gzip > ${BACKUP_DIR}/${BACKUP_FILE}

# Verify backup file exists and is not empty
if [ ! -s ${BACKUP_DIR}/${BACKUP_FILE} ]; then
    echo "[$(date)] ERROR: Backup file is empty or doesn't exist"
    exit 1
fi

# Get file size for logging
FILESIZE=$(du -h ${BACKUP_DIR}/${BACKUP_FILE} | cut -f1)
echo "[$(date)] Backup created: ${BACKUP_FILE} (${FILESIZE})"

# Upload to R2
echo "[$(date)] Uploading to R2..."
aws s3 cp ${BACKUP_DIR}/${BACKUP_FILE} s3://${R2_BUCKET}/database/${BACKUP_FILE} \
    --endpoint-url ${R2_ENDPOINT}

# Verify upload succeeded
if [ $? -eq 0 ]; then
    echo "[$(date)] Upload successful"
else
    echo "[$(date)] ERROR: Upload failed"
    exit 1
fi

# Delete local backup (keep only in R2)
rm ${BACKUP_DIR}/${BACKUP_FILE}
echo "[$(date)] Local backup deleted"

# Cleanup old backups (keep last 7 daily)
echo "[$(date)] Cleaning up old backups..."
aws s3 ls s3://${R2_BUCKET}/database/ --endpoint-url ${R2_ENDPOINT} | \
    grep "podforger-db-" | \
    sort -r | \
    tail -n +8 | \
    awk '{print $4}' | \
    xargs -I {} aws s3 rm s3://${R2_BUCKET}/database/{} --endpoint-url ${R2_ENDPOINT}

echo "[$(date)] Backup complete"
```

**Cron Schedule**:
```cron
# Daily database backup at 2 AM (low traffic time)
0 2 * * * /home/deploy/scripts/backup-db.sh >> /var/log/backup.log 2>&1

# Weekly backup on Sunday at 3 AM (keep separately)
0 3 * * 0 /home/deploy/scripts/backup-db-weekly.sh >> /var/log/backup.log 2>&1

# Monthly backup on 1st of month at 4 AM (keep separately)
0 4 1 * * /home/deploy/scripts/backup-db-monthly.sh >> /var/log/backup.log 2>&1
```

**Why 2 AM**:
- Lowest traffic time (most users asleep)
- Minimal impact on application performance
- Before business hours (completed before 8 AM)

---

### Backup Verification

**Problem**: Backups are useless if they can't be restored

**Solution**: Automated backup testing

**Monthly Restore Test Script** (`/home/deploy/scripts/test-restore.sh`):
```bash
#!/bin/bash
set -e

# Download latest backup from R2
LATEST_BACKUP=$(aws s3 ls s3://podforger-backups-prod/database/ --endpoint-url https://<account-id>.r2.cloudflarestorage.com | \
    sort -r | head -n 1 | awk '{print $4}')

echo "[$(date)] Testing restore of ${LATEST_BACKUP}"

aws s3 cp s3://podforger-backups-prod/database/${LATEST_BACKUP} /tmp/${LATEST_BACKUP} \
    --endpoint-url https://<account-id>.r2.cloudflarestorage.com

# Create test database
docker compose exec postgres psql -U podforger -c "CREATE DATABASE podforger_restore_test;"

# Restore backup to test database
gunzip -c /tmp/${LATEST_BACKUP} | docker compose exec -T postgres psql -U podforger podforger_restore_test

# Verify data integrity (check record counts)
USER_COUNT=$(docker compose exec postgres psql -U podforger podforger_restore_test -t -c "SELECT COUNT(*) FROM users;")
PODCAST_COUNT=$(docker compose exec postgres psql -U podforger podforger_restore_test -t -c "SELECT COUNT(*) FROM podcasts;")

echo "[$(date)] Restore successful: ${USER_COUNT} users, ${PODCAST_COUNT} podcasts"

# Cleanup
docker compose exec postgres psql -U podforger -c "DROP DATABASE podforger_restore_test;"
rm /tmp/${LATEST_BACKUP}

echo "[$(date)] Test complete"
```

**Cron Schedule**:
```cron
# Monthly restore test on 15th at 5 AM
0 5 15 * * /home/deploy/scripts/test-restore.sh >> /var/log/backup-test.log 2>&1
```

**Why Monthly Testing**:
- Verifies backups are restorable (not corrupted)
- Validates backup script is working correctly
- Practices disaster recovery procedure
- Low overhead (once per month)

---

### Database Restore Procedure

**Scenario**: Database corruption detected, need to restore from backup

**Estimated Time**: 10-30 minutes (depending on database size)

**Steps**:

1. **Stop Backend Services** (prevent writes to corrupted database):
   ```bash
   ssh deploy@api.podforger.com
   cd /home/deploy/podforger
   docker compose stop backend worker
   ```

2. **Download Latest Backup**:
   ```bash
   # List available backups
   aws s3 ls s3://podforger-backups-prod/database/ --endpoint-url https://<account-id>.r2.cloudflarestorage.com

   # Download specific backup
   aws s3 cp s3://podforger-backups-prod/database/podforger-db-20250315.sql.gz /tmp/ \
       --endpoint-url https://<account-id>.r2.cloudflarestorage.com
   ```

3. **Drop Corrupted Database** (⚠️ DESTRUCTIVE):
   ```bash
   docker compose exec postgres psql -U podforger -c "DROP DATABASE podforger;"
   docker compose exec postgres psql -U podforger -c "CREATE DATABASE podforger;"
   ```

4. **Restore Backup**:
   ```bash
   gunzip -c /tmp/podforger-db-20250315.sql.gz | docker compose exec -T postgres psql -U podforger podforger
   ```

5. **Verify Data Integrity**:
   ```bash
   # Check record counts
   docker compose exec postgres psql -U podforger podforger -c "SELECT COUNT(*) FROM users;"
   docker compose exec postgres psql -U podforger podforger -c "SELECT COUNT(*) FROM podcasts;"
   docker compose exec postgres psql -U podforger podforger -c "SELECT COUNT(*) FROM episodes;"

   # Check most recent data
   docker compose exec postgres psql -U podforger podforger -c "SELECT email, created_at FROM users ORDER BY created_at DESC LIMIT 5;"
   ```

6. **Restart Backend Services**:
   ```bash
   docker compose start backend worker
   docker compose logs -f backend
   ```

7. **Test Application**:
   - Visit https://www.podforger.com
   - Login with test account
   - Verify podcasts load correctly
   - Test episode generation

8. **Cleanup**:
   ```bash
   rm /tmp/podforger-db-20250315.sql.gz
   ```

**Data Loss**:
- All data after last backup (up to 24 hours) is lost
- Users who registered today will need to re-register
- Episodes generated today are lost (but can be regenerated)

**Communication**:
- Notify users via email about data loss
- Provide instructions to regenerate lost episodes
- Apologize for inconvenience

---

## Audio File Storage

### Why Audio Files Don't Need Traditional Backups

**Nature of Audio Files**:
- **Immutable**: Once generated, never modified (read-only)
- **Regenerable**: Can be recreated from database metadata (episode script)
- **Large**: 10-50MB per episode, 100GB+ total (expensive to backup)
- **Low Criticality**: Losing audio is inconvenient but not catastrophic

**S3/R2 Built-In Redundancy**:
- Files automatically replicated across multiple datacenters
- 99.999999999% (11 nines) durability guarantee
- Survives disk failures, server failures, even datacenter failures
- No additional backup needed beyond this

**Cost Comparison**:
- **Traditional backup**: 100GB audio x 2 copies = 200GB x $0.015 = $3/month
- **S3 redundancy**: Already included in $0.015/GB storage price
- **Savings**: $3/month (100% reduction)

---

### Versioning for User-Uploaded Files

**What**: Enable S3/R2 versioning for podcast cover images

**Why**:
- Users occasionally upload wrong image, need to revert
- Accidental deletions can be undone
- Protects against application bugs that overwrite files

**How**: R2 bucket versioning configuration
```bash
aws s3api put-bucket-versioning \
    --bucket podforger-audio-prod \
    --versioning-configuration Status=Enabled \
    --endpoint-url https://<account-id>.r2.cloudflarestorage.com
```

**Lifecycle Policy** (delete old versions after 30 days):
```json
{
  "Rules": [
    {
      "Id": "DeleteOldVersions",
      "Status": "Enabled",
      "NoncurrentVersionExpiration": {
        "NoncurrentDays": 30
      }
    }
  ]
}
```

**Why 30 Days**:
- Long enough to catch accidental deletions
- Short enough to avoid excessive storage costs
- Balances protection vs cost

**Cost Impact**:
- Versioning adds ~10% storage overhead (most files not updated)
- 100GB x 10% = 10GB x $0.015 = $0.15/month
- Acceptable cost for protection

---

### Disaster Recovery for Audio Files

**Scenario 1: Entire R2 Bucket Deleted**

**Recovery**:
1. Identify deleted episodes from database
2. Trigger episode regeneration for all episodes
3. TTS service recreates audio files
4. Upload to new R2 bucket

**Downtime**: 2-4 hours (depending on episode count)
**Data Loss**: None (audio is regenerated from database scripts)

**Prevention**:
- R2 bucket lifecycle policy prevents accidental deletion
- Require MFA for bucket deletion operations
- Regular restore tests to verify regeneration works

---

**Scenario 2: Partial Data Loss (Some Files Corrupted)**

**Recovery**:
1. Identify corrupted files (404 errors from frontend)
2. Lookup episode metadata from database
3. Regenerate audio for specific episodes
4. Upload to R2

**Downtime**: Minutes per episode
**Data Loss**: None

**Detection**:
- Monitor 404 errors from frontend
- Setup alert for >10 404s per hour
- Daily integrity check (random sample of 100 files)

---

## Application Code & Configuration

### Git Repository Backup

**Primary Repository**: GitHub (github.com/your-username/podforger)

**Why GitHub**:
- Industry standard for code hosting
- Distributed Git = every clone is a backup
- Multi-region redundancy (survives datacenter failures)
- Integrated with CI/CD pipelines
- Free for public/private repositories

**Additional Backups**:
- **Developer Laptop**: Local clone (updated daily)
- **Production VPS**: Clone in `/home/deploy/podforger` (updated on deploy)
- **Backup Repository**: GitLab or Bitbucket mirror (optional)

**Why Multiple Clones**:
- Protects against GitHub outage (rare but possible)
- Enables offline development
- No single point of failure

**Disaster Recovery**:
- If GitHub unavailable: Deploy from local clone
- If local clone lost: Re-clone from GitHub
- If both lost: Recovery from backup repository

**Cost**: $0 (Git is distributed, clones are free)

---

### Docker Image Backup

**Primary Registry**: Docker Hub or GitHub Container Registry

**Why Docker Registry**:
- Pre-built images enable fast deployment
- No need to rebuild from source during disaster
- Includes all dependencies (Python packages, system libraries)
- Tagged by version (can rollback to specific version)

**Backup Strategy**:
```bash
# Build and tag image
docker build -t podforger-backend:1.0.0 backend/
docker tag podforger-backend:1.0.0 yourusername/podforger-backend:1.0.0
docker tag podforger-backend:1.0.0 yourusername/podforger-backend:latest

# Push to Docker Hub
docker push yourusername/podforger-backend:1.0.0
docker push yourusername/podforger-backend:latest
```

**Retention Policy**:
- Keep last 10 tagged versions
- Keep last 3 monthly releases indefinitely
- Total storage: ~5GB (10 images x 500MB each)

**Disaster Recovery**:
```bash
# Pull latest image
docker pull yourusername/podforger-backend:latest

# Or pull specific version
docker pull yourusername/podforger-backend:1.0.0
```

**Cost**: Free (Docker Hub free tier: 1 private repo, unlimited public repos)

---

### Environment Variables Backup

**⚠️ CRITICAL**: Never commit `.env` files to Git

**Storage**: 1Password or LastPass (encrypted secrets manager)

**Backup Procedure**:
1. Export `.env` file from production server
2. Encrypt with GPG: `gpg -c backend/.env`
3. Store encrypted file in 1Password as secure note
4. Delete plaintext `.env` from local machine

**Why Encrypted Backup**:
- Contains API keys, database passwords, OAuth secrets
- Breach would compromise entire system
- Encryption adds defense-in-depth

**Recovery Procedure**:
1. Retrieve encrypted `.env` from 1Password
2. Decrypt: `gpg backend/.env.gpg`
3. Copy to production server: `scp backend/.env deploy@api.podforger.com:/home/deploy/podforger/backend/`
4. Delete decrypted file from local machine

**Rotation Schedule**:
- Rotate API keys every 90 days
- Update encrypted backup after rotation
- Keep last 3 versions (in case recent key compromised)

---

## Secrets Management

### Why Secrets Are the Highest Risk

**Impact of Secrets Leak**:
- **Database Password**: Attacker gains full read/write access to all user data
- **Stripe Secret Key**: Attacker can refund payments, steal customer data
- **JWT Secret**: Attacker can impersonate any user
- **AWS Keys**: Attacker can delete all audio files, rack up huge bills
- **OAuth Secrets**: Attacker can access user Google accounts

**Breach Scenarios**:
- Committed to Git (most common mistake)
- Exposed in logs or error messages
- Stolen from unencrypted backups
- Phished from developer laptop

---

### Secrets Storage Best Practices

**Environment Variables Only**:
```bash
# ✅ GOOD: Read from environment
DATABASE_URL = os.getenv("DATABASE_URL")

# ❌ BAD: Hardcoded in code
DATABASE_URL = "postgresql://podforger:secret123@localhost/podforger"
```

**Never Commit to Git**:
```gitignore
# .gitignore
.env
.env.local
.env.production
*.env
backend/.env
frontend/.env.local
```

**Separate Secrets by Environment**:
- **Development**: `.env.local` (fake API keys, local database)
- **Production**: `.env` (real API keys, production database)

**Minimal Access**:
- Only production VPS has production secrets
- Developers use development secrets locally
- CI/CD has separate secrets (read-only where possible)

---

### Secrets Rotation Schedule

**Frequency**:
- **High-Risk** (database, Stripe): Every 90 days
- **Medium-Risk** (API keys): Every 6 months
- **Low-Risk** (OAuth): Annually or after breach

**Rotation Procedure**:
1. Generate new secret in provider dashboard (Stripe, AWS, etc.)
2. Add new secret to production `.env` (keep old secret as fallback)
3. Deploy backend with both secrets
4. Test that new secret works
5. Remove old secret from `.env`
6. Revoke old secret in provider dashboard
7. Update encrypted backup in 1Password

**Why Keep Old Secret Temporarily**:
- Zero-downtime rotation
- Rollback if new secret doesn't work
- Gradual migration for multi-instance deployments

---

### Emergency Secrets Revocation

**Scenario**: API key leaked in GitHub commit, needs immediate revocation

**Immediate Actions** (within 1 hour):
1. **Revoke Compromised Key**: Login to provider (Stripe, AWS, etc.) and revoke key immediately
2. **Generate New Key**: Create replacement key
3. **Update Production**: SSH into VPS, update `.env`, restart services
4. **Verify Service**: Test that application still works with new key
5. **Git Cleanup**: Rewrite Git history to remove key (or make repo private if public)

**Post-Incident**:
- Audit logs for unauthorized usage of compromised key
- Notify affected users if data was accessed
- Document incident in security log
- Review secrets management practices

---

## Disaster Recovery Scenarios

### Scenario 1: Database Corruption

**Detection**:
- Application errors: `psycopg2.IntegrityError` or `DataError`
- Database logs: `ERROR: invalid page in block` or `corruption detected`
- Query failures: `SELECT` returns unexpected results

**Root Causes**:
- Disk corruption (bad sector on VPS SSD)
- PostgreSQL bug (rare but possible)
- OOM killer during write operation
- Filesystem issue (ext4 corruption)

**Impact**:
- Application cannot read/write data
- Users see error pages
- Cannot login, create podcasts, or generate episodes

---

**Recovery Procedure**:

**Step 1: Assess Damage** (5 minutes)
```bash
# Check PostgreSQL logs
docker compose logs postgres | tail -n 100

# Try to connect to database
docker compose exec postgres psql -U podforger podforger

# Check data integrity
\d users  # List table structure
SELECT COUNT(*) FROM users;
SELECT COUNT(*) FROM podcasts;
```

**Decision**:
- If queries work: Corruption is minor, might recover with `REINDEX`
- If queries fail: Corruption is severe, restore from backup required

**Step 2: Stop Services** (1 minute)
```bash
docker compose stop backend worker
```

**Step 3: Attempt Repair** (10 minutes - if minor corruption)
```bash
# Reindex all tables
docker compose exec postgres psql -U podforger podforger -c "REINDEX DATABASE podforger;"

# Check integrity again
docker compose exec postgres psql -U podforger podforger -c "SELECT COUNT(*) FROM users;"
```

**If Repair Fails**: Proceed to full restore

**Step 4: Restore from Backup** (10-20 minutes)
```bash
# Download latest backup
aws s3 cp s3://podforger-backups-prod/database/podforger-db-20250315.sql.gz /tmp/ \
    --endpoint-url https://<account-id>.r2.cloudflarestorage.com

# Drop corrupted database
docker compose exec postgres psql -U podforger -c "DROP DATABASE podforger;"
docker compose exec postgres psql -U podforger -c "CREATE DATABASE podforger;"

# Restore backup
gunzip -c /tmp/podforger-db-20250315.sql.gz | docker compose exec -T postgres psql -U podforger podforger
```

**Step 5: Verify Restore** (3 minutes)
```bash
# Check record counts
docker compose exec postgres psql -U podforger podforger -c "SELECT COUNT(*) FROM users;"
docker compose exec postgres psql -U podforger podforger -c "SELECT email FROM users ORDER BY created_at DESC LIMIT 5;"

# Check most recent podcast
docker compose exec postgres psql -U podforger podforger -c "SELECT title, created_at FROM podcasts ORDER BY created_at DESC LIMIT 1;"
```

**Step 6: Restart Services** (2 minutes)
```bash
docker compose start backend worker
docker compose logs -f backend
```

**Step 7: Test Application** (5 minutes)
- Visit https://www.podforger.com
- Login with test account
- Create new podcast (verify writes work)
- Generate episode (verify full stack works)

**Total Downtime**: 10-30 minutes
**Data Loss**: Up to 24 hours (since last backup)

---

**Post-Recovery Actions**:
1. **Investigate Root Cause**: Check VPS disk health with `smartctl`
2. **Notify Users**: Email explaining outage and data loss window
3. **Document Incident**: Add to `incidents/` directory with timeline
4. **Review Backup Frequency**: Consider hourly backups if this becomes recurring

---

### Scenario 2: VPS Failure (Complete Server Loss)

**Detection**:
- Application unreachable: `curl https://api.podforger.com` times out
- SSH connection fails: `ssh deploy@api.podforger.com` hangs
- Hetzner dashboard shows server offline or "rescue mode"

**Root Causes**:
- Hardware failure (motherboard, power supply, SSD)
- Datacenter network outage
- Kernel panic or OS corruption
- DDoS attack overwhelming server

**Impact**:
- Complete service outage (frontend, backend, database, API)
- Users cannot access application
- No new episodes can be generated

---

**Recovery Procedure**:

**Step 1: Assess Severity** (5 minutes)
- Check Hetzner status page: https://status.hetzner.com
- Try to access Hetzner console
- Contact Hetzner support if hardware issue

**Decision**:
- If temporary (network outage): Wait for Hetzner to fix
- If hardware failure: Provision new VPS immediately

**Step 2: Provision New VPS** (10 minutes)
```bash
# Login to Hetzner console
# Create new CX31 server (same specs as old one)
# Select Ubuntu 22.04 LTS
# Add SSH public key
# Note new IP address: 123.45.67.89
```

**Step 3: Initial Setup** (20 minutes)
```bash
# SSH into new server
ssh root@123.45.67.89

# Update system
apt update && apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Install Docker Compose
apt install docker-compose-plugin -y

# Install Nginx
apt install nginx certbot python3-certbot-nginx -y

# Install Tailscale
curl -fsSL https://tailscale.com/install.sh | sh
tailscale up
```

**Step 4: Deploy Application** (15 minutes)
```bash
# Create deploy user
adduser deploy
usermod -aG docker deploy
su - deploy

# Clone repository
git clone https://github.com/your-username/podforger.git
cd podforger

# Restore .env file from 1Password (retrieve encrypted backup)
# Decrypt and copy to backend/.env

# Start services (database will initialize empty)
docker compose up -d
```

**Step 5: Restore Database** (10-20 minutes)
```bash
# Download latest backup
aws s3 cp s3://podforger-backups-prod/database/podforger-db-20250315.sql.gz /tmp/ \
    --endpoint-url https://<account-id>.r2.cloudflarestorage.com

# Restore to PostgreSQL
gunzip -c /tmp/podforger-db-20250315.sql.gz | docker compose exec -T postgres psql -U podforger podforger

# Verify data
docker compose exec postgres psql -U podforger podforger -c "SELECT COUNT(*) FROM users;"
```

**Step 6: Configure Nginx + SSL** (10 minutes)
```bash
# Copy Nginx config from backup or repository
sudo cp /home/deploy/podforger/nginx/podforger.conf /etc/nginx/sites-available/
sudo ln -s /etc/nginx/sites-available/podforger.conf /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

# Get SSL certificate
sudo certbot --nginx -d api.podforger.com --email your-email@example.com --agree-tos --non-interactive
```

**Step 7: Update DNS** (5 minutes)
```bash
# Login to Cloudflare dashboard
# Update A record: api.podforger.com → 123.45.67.89
# Update A record: @ (podforger.com) → 123.45.67.89
# Wait 5 minutes for DNS propagation (TTL is usually 300 seconds)
```

**Step 8: Verify Application** (5 minutes)
```bash
# Test API
curl https://api.podforger.com/health

# Test frontend
curl https://www.podforger.com

# Login and test functionality
```

**Total Downtime**: 60-90 minutes
**Data Loss**: Up to 24 hours (since last backup)

---

**Post-Recovery Actions**:
1. **Harden Security**: Re-apply SSH hardening, firewall, Fail2ban
2. **Monitor New Server**: Check CPU, memory, disk for 24 hours
3. **Update Documentation**: New IP address, new Tailscale IP
4. **Review Incident**: Document timeline and lessons learned

---

### Scenario 3: Home Server Down (TTS Service Offline)

**Detection**:
- TTS jobs stuck in `pending` status
- Tailscale VPN connection failed from backend
- Home server unreachable: `ping 100.x.x.x` times out

**Root Causes**:
- Power outage at home
- Internet connection down
- GPU driver crash
- TTS Docker container crashed

**Impact**:
- Cannot generate new episodes (TTS jobs queued but not processed)
- Existing episodes and playback still work
- Users can browse library and manage podcasts

---

**Recovery Procedure**:

**Step 1: Assess Scope** (5 minutes)
```bash
# From backend VPS, check Tailscale connectivity
ssh deploy@api.podforger.com
tailscale ping 100.x.x.x  # Home server Tailscale IP

# Check TTS job queue
docker compose exec postgres psql -U podforger podforger -c \
  "SELECT COUNT(*), status FROM tts_jobs GROUP BY status;"
```

**Decision**:
- If <10 pending jobs: Wait for home server to recover
- If >10 pending jobs: Consider cloud TTS fallback

**Step 2: Cloud TTS Fallback** (15 minutes - if needed)
```bash
# Update backend configuration to use OpenAI TTS
# Edit backend/.env:
TTS_PROVIDER=openai
OPENAI_TTS_MODEL=tts-1

# Restart backend
docker compose restart backend

# Jobs will now use OpenAI TTS instead of home server
```

**Cost Impact**: $0.015 per 1K characters (~$1.50 per episode) vs $0 for home TTS

**Step 3: Fix Home Server** (variable time)
```bash
# Physical access to home server
# Check power, internet connection
# Restart TTS Docker container:
docker restart tts-service

# Check logs
docker logs tts-service

# Verify GPU accessible
nvidia-smi
```

**Step 4: Switch Back to Home TTS** (5 minutes - once home server recovered)
```bash
# Update backend configuration
# Edit backend/.env:
TTS_PROVIDER=vibevoice

# Restart backend
docker compose restart backend

# Verify TTS jobs processing
watch docker compose exec postgres psql -U podforger podforger -t -c \
  "SELECT COUNT(*) FROM tts_jobs WHERE status='pending';"
```

**Total Downtime**: 0-15 minutes (cloud fallback) or hours (wait for home server)
**Data Loss**: None (jobs queued, process when TTS returns)
**Extra Cost**: $0-50 (depending on cloud TTS usage)

---

**Post-Recovery Actions**:
1. **Investigate Home Server Issue**: Power supply, GPU health, Docker config
2. **Setup Monitoring**: Alert when TTS job queue exceeds 10 pending jobs
3. **Document Fallback**: Cloud TTS procedure for future incidents

---

### Scenario 4: Ransomware Attack

**Detection**:
- Files on VPS encrypted (`.encrypted` extension)
- Ransom note in home directory: `READ_ME_TO_DECRYPT.txt`
- Application cannot read files, database inaccessible
- Disk usage suddenly 100%

**Root Causes**:
- SSH password brute force succeeded (weak password)
- Compromised developer laptop with SSH key
- Vulnerability in application code (RCE exploit)
- Supply chain attack (compromised Docker image)

**Impact**:
- Complete service outage
- All data encrypted (database, code, logs)
- Ransom demand (typically 0.5-5 BTC = $20K-$200K)

---

**Recovery Procedure**:

**⚠️ DO NOT PAY RANSOM**: No guarantee of decryption, funds criminal activity

**Step 1: Isolate Infected Systems** (IMMEDIATE - 5 minutes)
```bash
# Disconnect VPS from network (via Hetzner console)
# Shutdown infected server: sudo shutdown now

# Change all passwords immediately:
# - Hetzner account
# - GitHub account
# - Cloudflare account
# - All API keys (Stripe, Brevo, Tavily, AWS)

# Revoke all SSH keys
```

**Step 2: Assess Damage** (30 minutes)
```bash
# Login to Hetzner rescue mode
# Mount encrypted disk as read-only
# Check which files are encrypted
ls -lah /mnt/disk/

# Identify ransomware variant (ransom note, file extension)
# Google "ransomware [variant] decryption tool"
# Check https://www.nomoreransom.org/ for free decryption
```

**Decision**:
- If free decryption available: Attempt decryption
- If no free decryption: Wipe server and restore from backups

**Step 3: Rebuild Clean Server** (60 minutes)
```bash
# Delete compromised VPS (destroy all data)
# Provision new VPS (see Scenario 2 for full procedure)
# Follow hardening checklist (SSH key-only, firewall, Fail2ban)
```

**Step 4: Restore from Backups** (30 minutes)
```bash
# Clone Git repository (guaranteed clean)
# Restore database from R2 backup (before attack date)
# Restore .env from encrypted backup in 1Password
# Deploy application
```

**Step 5: Rotate ALL Secrets** (60 minutes)
```bash
# Generate new secrets for:
# - Database password
# - JWT secret
# - Stripe API keys
# - AWS access keys
# - OAuth secrets
# - All other API keys

# Update .env with new secrets
# Revoke old secrets in provider dashboards
```

**Step 6: Security Audit** (2-4 hours)
```bash
# Investigate attack vector
# Review server logs (if available from backups)
# Check GitHub access logs for unauthorized commits
# Review Stripe logs for unauthorized API usage
# Scan developer laptops for malware

# Harden security:
# - Enforce 2FA on all accounts
# - Rotate all developer SSH keys
# - Update all dependencies (potential vulnerabilities)
# - Enable automatic security updates
# - Setup intrusion detection (fail2ban, OSSEC)
```

**Step 7: Notify Users** (required by law in many jurisdictions)
```text
Subject: Security Incident Notification

Dear PodForger Users,

On [DATE], we experienced a security incident affecting our systems.
We immediately took action to isolate affected systems and restore service.

WHAT HAPPENED:
Our production server was compromised by ransomware. We did not pay the
ransom and instead restored from secure backups.

WHAT DATA WAS AFFECTED:
- User accounts and email addresses (no passwords were compromised)
- Podcast configurations (restored from backup)
- Episode data (restored from backup)

WHAT DATA WAS NOT AFFECTED:
- Passwords (hashed with bcrypt, not decryptable)
- Payment information (stored by Stripe, not on our servers)

WHAT WE'RE DOING:
- Rebuilt all systems from scratch
- Rotated all API keys and secrets
- Enhanced security monitoring
- Conducting full security audit

WHAT YOU SHOULD DO:
- Change your PodForger password (out of abundance of caution)
- Enable two-factor authentication (if not already enabled)
- Monitor your account for suspicious activity

We sincerely apologize for this incident and have taken steps to prevent
recurrence.

Security Team
PodForger
```

**Total Downtime**: 4-8 hours
**Data Loss**: Up to 24 hours (since last backup)
**Cost**: $0 (no ransom paid) + time cost for recovery

---

**Post-Incident Actions**:
1. **File Police Report**: Ransomware is a crime, report to FBI/local authorities
2. **Security Audit**: Hire external security firm for penetration test
3. **Insurance**: Consider cyber insurance for future incidents
4. **Compliance**: Notify authorities if required (GDPR, CCPA)
5. **Documentation**: Detailed incident report with timeline and lessons learned

---

## Testing & Validation

### Why Test Disaster Recovery?

**Problem**: Untested backups are as good as no backups

**Real-World Example**:
- Company has daily backups for 5 years
- Disaster strikes, attempt restore
- Backup files are corrupted or incomplete
- Company loses all data

**Prevention**: Test disaster recovery procedures before disaster

---

### Monthly Restore Test

**Goal**: Verify backups are valid and restorable

**Procedure** (automated via cron):
```bash
#!/bin/bash
# /home/deploy/scripts/test-restore.sh

# Download latest backup
LATEST_BACKUP=$(aws s3 ls s3://podforger-backups-prod/database/ --endpoint-url https://<account-id>.r2.cloudflarestorage.com | \
    sort -r | head -n 1 | awk '{print $4}')

aws s3 cp s3://podforger-backups-prod/database/${LATEST_BACKUP} /tmp/${LATEST_BACKUP} \
    --endpoint-url https://<account-id>.r2.cloudflarestorage.com

# Create test database
docker compose exec postgres psql -U podforger -c "CREATE DATABASE podforger_restore_test;"

# Restore backup
gunzip -c /tmp/${LATEST_BACKUP} | docker compose exec -T postgres psql -U podforger podforger_restore_test

# Verify data integrity
USER_COUNT=$(docker compose exec postgres psql -U podforger podforger_restore_test -t -c "SELECT COUNT(*) FROM users;" | tr -d ' ')
PODCAST_COUNT=$(docker compose exec postgres psql -U podforger podforger_restore_test -t -c "SELECT COUNT(*) FROM podcasts;" | tr -d ' ')

# Check against production counts
PROD_USER_COUNT=$(docker compose exec postgres psql -U podforger podforger -t -c "SELECT COUNT(*) FROM users;" | tr -d ' ')

DIFF=$((PROD_USER_COUNT - USER_COUNT))

if [ $DIFF -gt 100 ]; then
    echo "[ALERT] Backup is stale: ${DIFF} users missing"
    # Send alert email
else
    echo "[OK] Backup is valid: ${USER_COUNT} users, ${PODCAST_COUNT} podcasts"
fi

# Cleanup
docker compose exec postgres psql -U podforger -c "DROP DATABASE podforger_restore_test;"
rm /tmp/${LATEST_BACKUP}
```

**Cron Schedule**:
```cron
# Monthly restore test on 15th at 5 AM
0 5 15 * * /home/deploy/scripts/test-restore.sh >> /var/log/backup-test.log 2>&1
```

---

### Quarterly Disaster Recovery Drill

**Goal**: Practice full disaster recovery under simulated crisis conditions

**Procedure**:
1. **Announce Drill**: Schedule 2-hour maintenance window
2. **Simulate Disaster**: Destroy VPS (provision new one)
3. **Execute Recovery**: Follow disaster recovery procedure
4. **Time Measurement**: Record time for each step
5. **Validation**: Verify application fully functional
6. **Post-Mortem**: Document issues encountered and solutions

**Metrics to Track**:
- Total downtime (goal: <60 minutes)
- Time to restore database (goal: <20 minutes)
- Time to configure infrastructure (goal: <40 minutes)
- Number of errors encountered
- Data loss amount (goal: 0 except expected 24-hour RPO)

**Improvements After Each Drill**:
- Update disaster recovery documentation
- Fix any issues discovered during drill
- Optimize slow steps (automate with scripts)
- Train team on procedures

---

### Backup Monitoring

**Daily Backup Success Check**:
```bash
#!/bin/bash
# /home/deploy/scripts/check-backup-success.sh

# Check if backup ran today
TODAY=$(date +%Y%m%d)
BACKUP_FILE="podforger-db-${TODAY}.sql.gz"

# Check R2 for today's backup
aws s3 ls s3://podforger-backups-prod/database/${BACKUP_FILE} --endpoint-url https://<account-id>.r2.cloudflarestorage.com

if [ $? -eq 0 ]; then
    echo "[OK] Backup successful: ${BACKUP_FILE}"
else
    echo "[ALERT] Backup missing for ${TODAY}"
    # Send alert email
fi
```

**Cron Schedule**:
```cron
# Check backup success at 10 AM (8 hours after backup runs)
0 10 * * * /home/deploy/scripts/check-backup-success.sh >> /var/log/backup-monitor.log 2>&1
```

**Alerts**:
- If backup missing: Email to admin@podforger.com
- If backup file size <1MB: Email alert (likely empty backup)
- If backup upload fails: Email alert immediately

---

## Cost Analysis

### Monthly Backup Costs

| Item | Calculation | Cost |
|------|-------------|------|
| **Database Backups** | | |
| Daily backups (7) | 7 x 20MB x $0.015/GB | $0.002 |
| Weekly backups (4) | 4 x 20MB x $0.015/GB | $0.001 |
| Monthly backups (12) | 12 x 20MB x $0.015/GB | $0.004 |
| **Subtotal** | 23 backups x 20MB = 460MB | **$0.01/month** |
| | | |
| **Audio File Versioning** | | |
| Current files | 100GB x $0.015/GB | $1.50 |
| Old versions (10%) | 10GB x $0.015/GB | $0.15 |
| **Subtotal** | 110GB storage | **$1.65/month** |
| | | |
| **Docker Images** | | |
| Docker Hub | Free tier | $0.00 |
| | | |
| **Secrets Storage** | | |
| 1Password | Personal plan | $5.00 |
| | | |
| **TOTAL** | | **$6.66/month** |

### Cost vs Value Analysis

**Backup Cost**: $6.66/month = $80/year

**Value of Data**:
- User data: Priceless (legal requirement to protect)
- Revenue data: Required for taxes and accounting
- Audio files: $10-50/episode to regenerate (TTS cost)
- Development time: Weeks to rebuild without backups

**ROI Calculation**:
- Single disaster recovery event without backups: 100+ hours @ $100/hour = $10K+
- Backup cost over 10 years: $800
- **ROI**: 12.5x return on investment

**Conclusion**: Backups are incredibly cost-effective insurance.

---

### Cost Optimization Opportunities

**Current Strategy**: $6.66/month

**Optimizations**:
1. **Reduce Database Backup Retention**: 7d + 2w + 6m = $0.005/month (50% reduction) - NOT RECOMMENDED (minimal savings)
2. **Skip Audio Versioning**: Save $0.15/month - NOT RECOMMENDED (valuable protection)
3. **Use Free Secrets Manager**: Save $5/month - NOT RECOMMENDED (security risk)

**Recommendation**: Current strategy is already optimal. $6.66/month is negligible cost for critical data protection.

---

## Monitoring & Alerts

### Backup Monitoring Dashboard

**Metrics to Track**:
- Backup success rate (last 30 days)
- Average backup size (trend over time)
- Backup duration (should be <5 minutes)
- Last successful backup timestamp
- R2 storage usage (alert at 80% capacity)

**Tools**:
- **Basic**: Cron job emails on failure
- **Advanced**: Grafana dashboard with Prometheus metrics
- **Enterprise**: Datadog or New Relic

**For Launch**: Cron job emails are sufficient (free, simple)

---

### Alert Configuration

**Critical Alerts** (immediate action required):
- Backup failed (email within 1 hour)
- Restore test failed (email same day)
- R2 storage >90% full (email immediately)
- Database size growing >10GB/day (potential abuse)

**Warning Alerts** (review within 24 hours):
- Backup size changed >50% (potential corruption)
- Backup duration >10 minutes (performance issue)
- R2 storage >80% full (plan capacity increase)

**Email Alert Script**:
```bash
#!/bin/bash
# Send email alert

SUBJECT="$1"
BODY="$2"
TO="admin@podforger.com"

echo "$BODY" | mail -s "$SUBJECT" "$TO"
```

**Integration with Backup Scripts**:
```bash
# In backup script, add:
if [ $? -ne 0 ]; then
    /home/deploy/scripts/send-alert.sh "Backup Failed" "Database backup failed at $(date)"
fi
```

---

## Summary & Checklist

### Pre-Launch Checklist

- [ ] **Database Backups**:
  - [ ] Daily backup script created and tested
  - [ ] Cron job scheduled for 2 AM daily
  - [ ] R2 bucket created for backup storage
  - [ ] Backup retention policy configured (7d + 4w + 12m)
  - [ ] Restore test script created
  - [ ] Monthly restore test scheduled

- [ ] **Audio Storage**:
  - [ ] R2 versioning enabled
  - [ ] Lifecycle policy configured (30-day retention)
  - [ ] CORS configured for frontend access

- [ ] **Application Code**:
  - [ ] Git repository backed up to GitHub
  - [ ] Docker images pushed to Docker Hub
  - [ ] .env files backed up to 1Password (encrypted)

- [ ] **Disaster Recovery**:
  - [ ] Database restore procedure documented and tested
  - [ ] VPS rebuild procedure documented
  - [ ] Home server failover tested (cloud TTS fallback)
  - [ ] Secrets rotation procedure documented

- [ ] **Monitoring**:
  - [ ] Backup success monitoring configured
  - [ ] Email alerts configured
  - [ ] Quarterly DR drill scheduled

### Post-Launch Actions

**First Month**:
- [ ] Test database restore (verify backup validity)
- [ ] Monitor backup success rate (should be 100%)
- [ ] Review backup costs (should match estimates)

**Quarterly**:
- [ ] Disaster recovery drill (full VPS rebuild)
- [ ] Review and update disaster recovery procedures
- [ ] Rotate secrets (database password, API keys)

**Annually**:
- [ ] Comprehensive security audit
- [ ] Review backup retention policy (adjust if needed)
- [ ] Update disaster recovery documentation

---

## Appendix: Quick Reference

### Restore Commands

**Database Restore**:
```bash
# Download backup
aws s3 cp s3://podforger-backups-prod/database/podforger-db-YYYYMMDD.sql.gz /tmp/ \
    --endpoint-url https://<account-id>.r2.cloudflarestorage.com

# Restore to PostgreSQL
gunzip -c /tmp/podforger-db-YYYYMMDD.sql.gz | docker compose exec -T postgres psql -U podforger podforger
```

**VPS Rebuild**:
```bash
# Provision new VPS, then:
git clone https://github.com/your-username/podforger.git
cd podforger
# Copy .env from 1Password
docker compose up -d
# Restore database (see above)
```

**Secrets Rotation**:
```bash
# Generate new secret
NEW_SECRET=$(openssl rand -hex 32)

# Update .env
sed -i "s/JWT_SECRET=.*/JWT_SECRET=${NEW_SECRET}/" backend/.env

# Restart services
docker compose restart backend
```

### Support Contacts

- **Hetzner Support**: https://www.hetzner.com/support
- **Cloudflare Support**: https://dash.cloudflare.com/?to=/:account/support
- **GitHub Support**: https://support.github.com/
- **1Password Support**: https://support.1password.com/

---

**End of Backup & Disaster Recovery Guide**

**Next**: Read SECURITY_HARDENING_CHECKLIST.md for security preparation.
