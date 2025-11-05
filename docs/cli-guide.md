# PodForger CLI Guide

Comprehensive guide to the PodForger command-line interface for managing podcast generation workflows.

---

## Table of Contents

- [Installation](#installation)
- [Quick Start](#quick-start)
- [Commands Reference](#commands-reference)
- [Workflow Examples](#workflow-examples)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)

---

## Installation

### Prerequisites

- **Docker & Docker Compose**: For containerized services
- **Python 3.11+**: For CLI execution
- **Ollama**: Self-hosted LLM server (Gemma 3 models)

### Install CLI Dependencies

```bash
# From project root
pip install -r scripts/requirements.txt
```

### Verify Installation

```bash
./podforger_cli.py --version
# Output: PodForger CLI, version 0.1.0
```

---

## Quick Start

### First-Time Setup

```bash
# 1. Interactive setup wizard (recommended)
./podforger_cli.py setup

# 2. Deploy containers and load seed data
./podforger_cli.py deploy

# 3. Validate system readiness
./podforger_cli.py validate
```

### Daily Workflow

```bash
# 1. Fetch latest articles from RSS sources
./podforger_cli.py ingest-rss

# 2. Classify article relevance for podcasts
./podforger_cli.py classify

# 3. Generate today's podcast episode
./podforger_cli.py generate-episode

# 4. Check system status
./podforger_cli.py status
```

---

## Commands Reference

### `setup` - Interactive Setup Wizard

**Purpose**: First-time configuration with guided prompts.

**Usage**:
```bash
./podforger_cli.py setup
```

**What It Does**:
1. Prompts for database credentials (host, port, user, password)
2. Configures Ollama URL and model names
3. (Optional) Configures Tavily API key
4. Saves configuration to `.env` file
5. Offers to run `deploy` command immediately

**When to Use**:
- Fresh PodForger installation
- After changing infrastructure (e.g., new database host)
- To regenerate `.env` file with different settings

---

### `validate` - System Readiness Check

**Purpose**: Verify all components are operational before workflows.

**Usage**:
```bash
./podforger_cli.py validate
```

**Checks Performed**:
- ✅ Docker containers running (PostgreSQL, PgAdmin, API)
- ✅ Database connectivity
- ✅ Required database tables exist
- ✅ Minimum data (1 podcast, 1 caster, 1 RSS source, 1 LLM config)
- ✅ Ollama connectivity and model availability
- ⚠️  Tavily API (optional, shows warning if not configured)

**Exit Codes**:
- `0`: All checks passed, system ready
- `1`: One or more checks failed

**Example Output**:
```
🎙️  PODFORGER SYSTEM VALIDATION

📦 DOCKER CONTAINERS
  ✅ PostgreSQL       (Up 2 hours)
  ✅ PgAdmin          (Up 2 hours)
  ✅ PodForger API    (Up 2 hours)

🗄️  DATABASE CONNECTIVITY
  ✅ PostgreSQL accessible at localhost:5432

📊 DATABASE SCHEMA
  ✅ All required tables exist
  • podcasts: 1 rows
  • casters: 3 rows
  • rss_sources: 3 rows

✅ MINIMUM DATA REQUIREMENTS
  ✅ Active Podcasts: 1 (minimum: 1)
  ✅ Casters: 3 (minimum: 1)
  ✅ RSS Sources: 3 (minimum: 1)
  ✅ LLM Configurations: 5 (minimum: 1)

🤖 LLM CONNECTIVITY
  ✅ Script Generation: gemma3:12b @ http://iw-dev-01:11434
  ✅ Classification: gemma3:4b @ http://iw-dev-01:11434
  ✅ Default: gemma3:12b @ http://iw-dev-01:11434

✅ SYSTEM READY
All checks passed! PodForger is ready for episode generation.
```

---

### `deploy` - Container Deployment

**Purpose**: Start/restart containers, deploy schema, and load seed data.

**Usage**:
```bash
./podforger_cli.py deploy
```

**Interactive Prompts**:

1. **Container Management**:
   - `1. Start all containers` - Use if containers are stopped
   - `2. Restart all containers` - Use to reload configuration
   - `3. Stop all containers` - Use to shut down system
   - `4. Skip` - Use if containers already running

2. **Schema Deployment** (if missing):
   - Prompts to run Alembic migrations
   - Creates all database tables and constraints

3. **Seed Data Loading**:
   - If no data exists: Offers to load seed data
   - If data exists: Offers to **replace** (⚠️ destructive) or skip

**Seed Data Contents**:
- **1 Podcast**: "PodForger Tech Cast" (tech news podcast)
- **3 Casters**:
  - Alex Rivera (Host) - Enthusiastic tech evangelist
  - Jordan Chen (Co-host) - Skeptical pragmatist
  - Sam Patel (Analyst) - Data-driven technical expert
- **3 RSS Sources**:
  - TechCrunch (startup news)
  - Ars Technica (tech analysis)
  - The Verge (consumer tech)
- **5 LLM Configurations**:
  - Gemma 3:12b - Script generation
  - Gemma 3:4b - Article classification
  - Gemma 3:12b - Topic generation
  - Gemma 3:12b - Summarization
  - Gemma 3:12b - General/default

**Example Workflow**:
```bash
$ ./podforger_cli.py deploy

Container Management:
1. Start all containers
2. Restart all containers
3. Stop all containers
4. Skip (containers already running)
Select action [1]: 1

Starting containers...
✅ Containers started
Waiting for PostgreSQL to be ready...
✅ PostgreSQL is ready!

Database schema does not exist
Do you want to deploy the schema using Alembic migrations? [Y/n]: Y
Running Alembic migrations...
✅ Schema deployed successfully

Database already contains 1 podcast(s)
Seed Data Options:
1. Replace all data (⚠️  ALL EXISTING DATA WILL BE LOST)
2. Skip seeding (keep existing data)
Select action [2]: 2
Seed data skipped - keeping existing data

✅ DEPLOYMENT COMPLETE
```

---

### `status` - System Dashboard

**Purpose**: Display comprehensive system health and activity metrics.

**Usage**:
```bash
./podforger_cli.py status
```

**Information Displayed**:

1. **System Health**:
   - Database connection status
   - Ollama LLM connectivity
   - Tavily API configuration status

2. **Database Statistics**:
   - Active podcasts, casters, RSS sources
   - Article counts (total, pending classification, relevant)
   - Episode counts (total, completed, in progress)

3. **Recent Activity**:
   - Last RSS fetch timestamp
   - Last classification timestamp
   - Last completed episode (title and date)

4. **System Readiness**:
   - Assessment of ability to generate episodes
   - Recommendations for next actions

**Example Output**:
```
🎙️  PODFORGER STATUS DASHBOARD

📦 SYSTEM HEALTH
  ✅ Database:          Connected
  ✅ Ollama LLM:        Connected (http://iw-dev-01:11434)
  ⚠️  Tavily API:        Not configured (optional)

🗄️  DATABASE STATISTICS
  • Podcasts:                     1 active
  • Casters:                      3 configured
  • RSS Sources:                  3 active

  • Total Articles:             127 fetched
  ⚠️  Pending Classification:      42 articles
  • Relevant Articles:           85 classified

  • Total Episodes:               5 created
  • Completed:                    4 episodes
  🔄 In Progress:                  1 episodes

📊 RECENT ACTIVITY
  • Last RSS fetch:       2 hours ago
  • Last classification:  30 minutes ago
  • Last episode:         "Tech News 2025-10-26" (1 hour ago)

✅ SYSTEM READINESS
┌─────────────────────────────────────────┐
│ ✅ System is READY for episode generation │
│                                         │
│ You have 85 relevant articles classified│
│ and ready.                              │
│                                         │
│ Run: ./podforger_cli.py generate-episode│
└─────────────────────────────────────────┘
```

---

### `ingest-rss` - Fetch Articles

**Purpose**: Retrieve articles from configured RSS sources.

**Usage**:
```bash
./podforger_cli.py ingest-rss
```

**Behavior**:
- **<5 active sources**: Automatically ingests all sources
- **≥5 active sources**: Prompts for specific source selection or "all"

**What Happens**:
1. Fetches RSS feed XML from each source
2. Parses article metadata (title, URL, published date)
3. Extracts full article content (1500+ words, not just summaries)
4. Stores articles in `rss_articles` table
5. Deduplicates based on URL (skips already-fetched articles)

**Example Output**:
```
📡 RSS ARTICLE INGESTION

Fetching RSS sources...

┌────┬───────────────┬────────────────────────┬──────────────────────┬──────────┐
│ ID │ Name          │ Category               │ URL                  │ Status   │
├────┼───────────────┼────────────────────────┼──────────────────────┼──────────┤
│ 1  │ TechCrunch    │ Startup & Tech News    │ https://...          │ ✅ Active │
│ 2  │ Ars Technica  │ Tech Analysis & Science│ https://...          │ ✅ Active │
│ 3  │ The Verge     │ Consumer Tech & Culture│ https://...          │ ✅ Active │
└────┴───────────────┴────────────────────────┴──────────────────────┴──────────┘

Found 3 active source(s). Ingesting all...
Ingesting articles from all sources...

✅ Ingestion Complete

📰 TechCrunch:
   • Articles fetched: 25
   • New articles: 12

📰 Ars Technica:
   • Articles fetched: 18
   • New articles: 8

📰 The Verge:
   • Articles fetched: 22
   • New articles: 10

Total Summary:
  • Total articles fetched: 65
  • Total new articles: 30

✅ RSS ingestion completed successfully

Next steps:
  • Run ./podforger_cli.py classify to classify articles
  • Run ./podforger_cli.py status to see updated counts
```

**Scheduling Recommendation**:
Run every 6 hours via cron:
```cron
0 */6 * * * cd /path/to/podforger && ./podforger_cli.py ingest-rss
```

---

### `classify` - Article Classification

**Purpose**: Use LLM to classify article relevance to podcast topics.

**Usage**:
```bash
./podforger_cli.py classify
```

**Behavior**:
- **<5 active podcasts**: Automatically classifies for all podcasts
- **≥5 active podcasts**: Prompts for specific podcast selection

**What Happens**:
1. Fetches unclassified articles from database
2. For each article:
   - Sends article title + content to Ollama (Gemma 3:4b)
   - LLM evaluates relevance based on podcast `topic_keywords`
   - Stores classification result (`relevant` or `not_relevant`)
   - Tracks LLM usage (tokens, cost)
3. Updates `rss_articles.classification_result` and `classified_at`

**Example Output**:
```
🤖 ARTICLE CLASSIFICATION

Fetching podcasts...

┌────┬────────────────────┬──────────────────────┬──────────┐
│ ID │ Title              │ Topics               │ Status   │
├────┼────────────────────┼──────────────────────┼──────────┤
│ 1  │ PodForger Tech Cast│ AI, ML, cloud, ...   │ ✅ Active │
└────┴────────────────────┴──────────────────────┴──────────┘

Found 1 active podcast(s). Processing all...

Processing: PodForger Tech Cast
  Found 30 unclassified articles
  ⠋ Classifying articles for PodForger Tech Cast...

  ✅ Classified: 30 articles
  📰 Relevant: 22 articles

✅ Classification Complete

  • Total classified: 30
  • Relevant: 22 (73.3%)
  • Not relevant: 8

LLM Usage:
  • Model: gemma3:4b
  • Tokens: 45,230

✅ Article classification completed successfully

Next steps:
  • Run ./podforger_cli.py generate-episode to create podcast
  • Run ./podforger_cli.py status to see updated dashboard
```

**Performance Notes**:
- Gemma 3:4b processes ~10 articles/minute
- No batching (processes articles sequentially)
- Tavily API **NOT** used for classification (only for topic context retrieval)

---

### `generate-episode` - Create Podcast

**Purpose**: Generate complete podcast episode from classified articles.

**Usage**:
```bash
./podforger_cli.py generate-episode
```

**Interactive Prompts**:

1. **Podcast Selection**:
   - Shows list of active podcasts
   - Offers "Use default podcast?" (seed data podcast)
   - Allows manual ID selection

2. **Episode Date**:
   - Defaults to today (`YYYY-MM-DD`)
   - Can specify custom date for historical episodes

3. **Confirmation**:
   - Shows summary (podcast name, date)
   - Confirms before triggering generation

**Generation Pipeline** (automated):

1. **Content Generation** (`generating_content`):
   - Fetches relevant articles for date range
   - Validates minimum article count

2. **Topic Generation** (`generating_topics`):
   - LLM analyzes articles to discover themes
   - Creates 3-5 topics with descriptions
   - Assigns articles to topics

3. **Script Writing** (`writing_script`):
   - Generates intro segment (host welcome)
   - For each topic: creates dialogue between casters
   - Generates outro segment (wrap-up)
   - Creates transitions between segments

4. **Audio Generation** (`generating_audio`):
   - Sends scripts to VibeVoice TTS
   - Generates audio for each segment
   - Maps caster personality to voice characteristics

5. **Audio Processing** (`processing_audio`):
   - Normalizes audio levels
   - Applies compression and EQ
   - Adds fade-ins/fade-outs

6. **Concatenation** (`concatenating_audio`):
   - Combines all segments in order
   - Adds crossfades between segments
   - Exports final MP3 file

7. **Completion** (`completed`):
   - Episode ready for playback/distribution

**Status Monitoring**:
- Polls status every 30 seconds
- Shows live progress panel with:
  - Current status (with emoji + color)
  - Episode title and podcast name
  - Progress percentage (if available)
  - Error message (if failed)

**Example Output**:
```
🎙️  EPISODE GENERATION

Fetching podcasts...

┌────┬────────────────────┬──────────┐
│ ID │ Title              │ Status   │
├────┼────────────────────┼──────────┤
│ 1  │ PodForger Tech Cast│ ✅ Active │
└────┴────────────────────┴──────────┘

Default: PodForger Tech Cast (ID: 1)
Use default podcast? [Y/n]: Y
Episode date (YYYY-MM-DD) [2025-10-26]:

Generation Summary:
  • Podcast: PodForger Tech Cast
  • Date: 2025-10-26

Proceed with episode generation? [Y/n]: Y

Triggering episode generation...
✅ Episode generation started (ID: 42)

Monitoring episode generation (ID: 42)...
Press Ctrl+C to stop monitoring (generation will continue)

┌─ Episode #42 ─────────────────────────────┐
│ ✍️  Status: Writing scripts                │
│ 📝 Title: Tech News - October 26, 2025    │
│ 🎙️  Podcast: PodForger Tech Cast          │
│ 📊 Progress: 35%                          │
└───────────────────────────────────────────┘

[Updates every 30 seconds until completion]

═══════════════════════════════════════════

┌─ Episode #42 ────────────────────────────┐
│ ✅ EPISODE COMPLETE                       │
│                                           │
│ Title: Tech News - October 26, 2025      │
│ Duration: 18 minutes                      │
│ Segments: 7                               │
│ Topics: 4                                 │
│                                           │
│ Audio File: /data/episodes/ep_42.mp3     │
│                                           │
│ Episode is ready for playback or          │
│ distribution                              │
└───────────────────────────────────────────┘

✅ Episode generation completed successfully!
```

**Typical Duration**: 5-15 minutes depending on:
- Number of topics (3-5)
- Article count (10-30)
- LLM response time
- TTS processing speed

**Timeout**: 30 minutes (1800 seconds)

---

## Workflow Examples

### Example 1: Daily News Podcast

**Goal**: Generate daily tech news podcast every morning at 6 AM.

**Cron Jobs**:
```cron
# Fetch articles every 6 hours
0 */6 * * * cd /path/to/podforger && ./podforger_cli.py ingest-rss

# Classify articles at 5:30 AM
30 5 * * * cd /path/to/podforger && ./podforger_cli.py classify

# Generate episode at 6:00 AM
0 6 * * * cd /path/to/podforger && ./podforger_cli.py generate-episode <<< $'Y\n\nY'
```

**Manual Verification**:
```bash
# Check if episode completed
./podforger_cli.py status

# If issues, validate system
./podforger_cli.py validate
```

---

### Example 2: Weekly Digest

**Goal**: Generate weekly roundup every Sunday at 10 AM.

**Workflow**:
```bash
# Saturday evening: Fetch week's articles
./podforger_cli.py ingest-rss

# Sunday morning: Classify
./podforger_cli.py classify

# Sunday morning: Generate with custom date
./podforger_cli.py generate-episode
# Select podcast: PodForger Tech Cast
# Enter date: 2025-10-27 (Sunday)
# Confirm: Y
```

**Automation**:
```cron
0 22 * * 6 cd /path/to/podforger && ./podforger_cli.py ingest-rss
0 9 * * 0 cd /path/to/podforger && ./podforger_cli.py classify
0 10 * * 0 cd /path/to/podforger && ./podforger_cli.py generate-episode <<< $'Y\n\nY'
```

---

### Example 3: On-Demand Episode

**Goal**: Create episode for specific date with selected sources.

**Workflow**:
```bash
# 1. Ingest from specific source (e.g., TechCrunch)
./podforger_cli.py ingest-rss
# Choose: 2. Select specific source
# Enter ID: 1 (TechCrunch)

# 2. Classify for target podcast
./podforger_cli.py classify
# Enter Podcast ID: 1

# 3. Generate with custom date
./podforger_cli.py generate-episode
# Use default? N
# Enter Podcast ID: 1
# Enter date: 2025-10-20
# Confirm: Y

# 4. Monitor progress
# (Status updates every 30 seconds)

# 5. Verify completion
./podforger_cli.py status
```

---

## Configuration

### Environment Variables

PodForger CLI reads configuration from `.env` file (created by `setup` command):

```bash
# Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=podforger
POSTGRES_USER=podforger
POSTGRES_PASSWORD=podforger123

# API
PODFORGER_API_URL=http://localhost:8000

# Ollama
OLLAMA_BASE_URL=http://iw-dev-01:11434
OLLAMA_MODEL_SCRIPT=gemma3:12b
OLLAMA_MODEL_CLASSIFICATION=gemma3:4b
OLLAMA_MODEL_DEFAULT=gemma3:12b

# Tavily (optional)
TAVILY_API_KEY=your_key_here
```

### Changing Configuration

**Option 1**: Re-run setup wizard
```bash
./podforger_cli.py setup
```

**Option 2**: Manually edit `.env`
```bash
nano .env
# Edit values
# Restart API container to reload
docker-compose restart podforger-api
```

**Option 3**: Environment variable override
```bash
export OLLAMA_BASE_URL="http://new-ollama-host:11434"
./podforger_cli.py validate
```

---

## Troubleshooting

### Issue: "Docker containers not running"

**Symptoms**:
```
❌ PostgreSQL       (Not running)
❌ PgAdmin          (Not running)
❌ PodForger API    (Not running)
```

**Solution**:
```bash
./podforger_cli.py deploy
# Select: 1. Start all containers
```

---

### Issue: "Cannot connect to PostgreSQL"

**Symptoms**:
```
❌ Cannot connect to PostgreSQL: could not connect to server
```

**Checks**:
1. Is container running?
   ```bash
   docker ps | grep postgres
   ```

2. Is port accessible?
   ```bash
   telnet localhost 5432
   ```

3. Are credentials correct?
   ```bash
   cat .env | grep POSTGRES
   ```

**Solution**:
```bash
# Restart PostgreSQL container
docker-compose restart podforger-postgres

# Wait 10 seconds, then validate
sleep 10
./podforger_cli.py validate
```

---

### Issue: "Missing database tables"

**Symptoms**:
```
❌ Missing tables: podcasts, casters, episodes
```

**Solution**:
```bash
# Run Alembic migrations
cd backend
alembic upgrade head

# Or use deploy command
./podforger_cli.py deploy
# Select: Deploy schema? Y
```

---

### Issue: "No active podcasts configured"

**Symptoms**:
```
❌ Active Podcasts: 0 (minimum: 1)
```

**Solution**:
```bash
# Load seed data
./podforger_cli.py deploy
# Select: Load seed data? Y
```

---

### Issue: "Ollama model not found"

**Symptoms**:
```
❌ Script Generation (gemma3:12b): Model 'gemma3:12b' not found
```

**Checks**:
1. Is Ollama running?
   ```bash
   curl http://iw-dev-01:11434/api/tags
   ```

2. Which models are available?
   ```bash
   ollama list
   ```

**Solution**:
```bash
# Pull missing model
ollama pull gemma3:12b
ollama pull gemma3:4b

# Verify
./podforger_cli.py validate
```

---

### Issue: "No unclassified articles"

**Symptoms**:
```
⚠️  No unclassified articles for 'PodForger Tech Cast'
```

**Solution**:
```bash
# Fetch new articles first
./podforger_cli.py ingest-rss

# Then classify
./podforger_cli.py classify
```

---

### Issue: "Episode generation timeout"

**Symptoms**:
```
⚠️  Timeout reached (1800s). Episode may still be generating.
```

**Checks**:
1. Is API container healthy?
   ```bash
   docker logs podforger-api --tail 50
   ```

2. Is episode stuck?
   ```bash
   ./podforger_cli.py status
   # Check "In Progress" count
   ```

**Solution**:
```bash
# Check API logs for errors
docker logs podforger-api --tail 100

# If stuck, restart API
docker-compose restart podforger-api

# Re-trigger generation with new date
./podforger_cli.py generate-episode
```

---

### Issue: "Permission denied: ./podforger_cli.py"

**Symptoms**:
```bash
$ ./podforger_cli.py validate
bash: ./podforger_cli.py: Permission denied
```

**Solution**:
```bash
# Make executable
chmod +x podforger_cli.py

# Or run with python
python3 podforger_cli.py validate
```

---

### Issue: "ModuleNotFoundError: No module named 'click'"

**Symptoms**:
```
ModuleNotFoundError: No module named 'click'
```

**Solution**:
```bash
# Install CLI dependencies
pip install -r scripts/requirements.txt

# Verify installation
pip list | grep -E "(click|rich|httpx|sqlalchemy)"
```

---

## Advanced Usage

### Scripting with CLI

**Example**: Automated episode generation with error handling

```bash
#!/bin/bash
# generate_daily_episode.sh

set -e  # Exit on error

LOG_FILE="/var/log/podforger/daily_$(date +%Y%m%d).log"

echo "=== PodForger Daily Episode $(date) ===" >> "$LOG_FILE"

# Step 1: Validate system
if ! ./podforger_cli.py validate >> "$LOG_FILE" 2>&1; then
    echo "ERROR: System validation failed" >> "$LOG_FILE"
    exit 1
fi

# Step 2: Ingest articles
echo "Ingesting RSS articles..." >> "$LOG_FILE"
if ! ./podforger_cli.py ingest-rss >> "$LOG_FILE" 2>&1; then
    echo "ERROR: RSS ingestion failed" >> "$LOG_FILE"
    exit 1
fi

# Step 3: Classify articles
echo "Classifying articles..." >> "$LOG_FILE"
if ! ./podforger_cli.py classify >> "$LOG_FILE" 2>&1; then
    echo "ERROR: Classification failed" >> "$LOG_FILE"
    exit 1
fi

# Step 4: Generate episode (auto-confirm with default date)
echo "Generating episode..." >> "$LOG_FILE"
if ! ./podforger_cli.py generate-episode <<< $'Y\n\nY' >> "$LOG_FILE" 2>&1; then
    echo "ERROR: Episode generation failed" >> "$LOG_FILE"
    exit 1
fi

echo "SUCCESS: Daily episode completed" >> "$LOG_FILE"
```

### Monitoring with Status Checks

**Example**: Prometheus-style metrics from status

```bash
#!/bin/bash
# export_metrics.sh

# Run status and parse output
STATUS_OUTPUT=$(./podforger_cli.py status 2>&1)

# Extract metrics (example)
TOTAL_ARTICLES=$(echo "$STATUS_OUTPUT" | grep "Total Articles:" | awk '{print $4}')
COMPLETED_EPISODES=$(echo "$STATUS_OUTPUT" | grep "Completed:" | awk '{print $3}')

# Export to Prometheus textfile collector
cat > /var/lib/prometheus/node-exporter/podforger.prom <<EOF
# HELP podforger_articles_total Total articles fetched
# TYPE podforger_articles_total gauge
podforger_articles_total $TOTAL_ARTICLES

# HELP podforger_episodes_completed Completed episodes
# TYPE podforger_episodes_completed gauge
podforger_episodes_completed $COMPLETED_EPISODES
EOF
```

---

## Support

For issues, questions, or feature requests:

- **GitHub Issues**: https://github.com/yourusername/podforger/issues
- **Documentation**: See `docs/` directory
- **API Reference**: See `docs/api-design.md`
- **Architecture**: See `docs/architecture.md`

---

## Appendix: Command Summary

| Command | Purpose | When to Use |
|---------|---------|-------------|
| `setup` | Interactive configuration | First-time setup, config changes |
| `validate` | System readiness check | Before workflows, troubleshooting |
| `deploy` | Start containers, load data | Initial deployment, resets |
| `status` | System dashboard | Monitor health, check activity |
| `ingest-rss` | Fetch articles | Daily/hourly, before classification |
| `classify` | LLM article relevance | After ingestion, before generation |
| `generate-episode` | Create podcast | Final step, on-demand episodes |

---

**Document Version**: 1.0
**Last Updated**: 2025-10-26
**PodForger Version**: 0.1.0
