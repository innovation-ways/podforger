# Episode Generation E2E Testing Scripts

This directory contains scripts for testing the complete episode generation pipeline from end to end.

## Scripts Overview

### 1. `trigger_rss_fetch.py`
Triggers RSS feed retrieval for all active RSS sources and monitors completion.

**Usage:**
```bash
python scripts/trigger_rss_fetch.py [--verbose|--quiet]
```

**What it does:**
- Finds all active RSS sources in the database
- Creates task queue entries for each source
- Monitors `rss_fetch_jobs` table until all jobs complete
- Reports new articles fetched, duplicates, and errors
- Prints comprehensive summary with statistics

**Exit Codes:**
- `0`: Success - All fetch jobs completed
- `1`: General error (database connection, etc.)
- `2`: Partial failure - Some fetch jobs failed
- `3`: Validation error - No active RSS sources found

---

### 2. `trigger_classification.py`
Triggers article classification for a specific podcast and monitors completion.

**Usage:**
```bash
python scripts/trigger_classification.py [--podcast-id ID] [--verbose|--quiet]
```

**Parameters:**
- `--podcast-id`: Podcast ID to classify articles for (default: 1)
- `--verbose`: Enable detailed progress output
- `--quiet`: Suppress output except errors and summary

**What it does:**
- Validates podcast exists
- Counts unclassified articles (last 7 days)
- Creates classification task in task queue
- Monitors `classification_jobs` table with real-time progress
- Reports relevant/irrelevant article counts
- Prints classification summary with timing

**Exit Codes:**
- `0`: Success - Classification completed
- `1`: General error (database connection, etc.)
- `2`: Classification job failed
- `3`: Validation error - No articles to classify

---

### 3. `trigger_episode_generation.py`
Triggers episode generation for a specific podcast and date, monitors through state machine.

**Usage:**
```bash
python scripts/trigger_episode_generation.py [--podcast-id ID] [--date YYYY-MM-DD] [--verbose|--quiet]
```

**Parameters:**
- `--podcast-id`: Podcast ID to generate episode for (default: 1)
- `--date`: Episode date in YYYY-MM-DD format (default: today)
- `--verbose`: Enable detailed progress output
- `--quiet`: Suppress output except errors and summary

**What it does:**
- Validates podcast exists
- Creates episode generation task in task queue
- Monitors episode through complete state machine:
  - `pending` → `generating_content` → `generating_topics` →
  - `writing_script` → `generating_audio` → `processing_audio` →
  - `concatenating_audio` → `completed`
- Reports progress at each state transition
- Prints episode summary with topics, segments, audio details, and cost

**Exit Codes:**
- `0`: Success - Episode completed
- `1`: General error (database connection, etc.)
- `2`: Episode generation failed
- `3`: Validation error - Podcast not found

---

### 4. `e2e_test_episode_pipeline.py`
Runs the complete pipeline in sequence: RSS fetch → Classification → Episode generation.

**Usage:**
```bash
python scripts/e2e_test_episode_pipeline.py [--podcast-id ID] [--date YYYY-MM-DD] [--verbose|--quiet]
```

**Parameters:**
- `--podcast-id`: Podcast ID to generate episode for (default: 1)
- `--date`: Episode date in YYYY-MM-DD format (default: today)
- `--verbose`: Enable detailed progress output
- `--quiet`: Suppress output except errors and summary

**What it does:**
1. **Phase 1**: RSS Feed Retrieval
   - Fetches from all active RSS sources
   - Waits for all fetch jobs to complete
   - Reports article counts

2. **Phase 2**: Article Classification
   - Classifies articles for specified podcast
   - Monitors progress with relevance statistics
   - Reports classification results

3. **Phase 3**: Episode Generation
   - Generates episode for specified date
   - Monitors through complete state machine
   - Reports episode details and cost

4. **Final Summary**: Comprehensive report of all three phases

**Exit Codes:**
- `0`: Success - All phases completed
- `1`: General error (database connection, etc.)
- `2`: Phase 1 failed (RSS fetch)
- `3`: Phase 2 failed (classification)
- `4`: Phase 3 failed (episode generation)

---

## Environment Requirements

All scripts require the following environment variable:

```bash
export DATABASE_URL="postgresql://user:password@host:port/database"
```

The scripts will automatically convert this to the async format (`postgresql+asyncpg://`) if needed.

## Output Modes

All scripts support three output modes:

### Normal Mode (Default)
Shows key milestones and progress updates:
```bash
python scripts/trigger_rss_fetch.py
```

### Verbose Mode
Shows detailed progress, timing, and debug information:
```bash
python scripts/trigger_rss_fetch.py --verbose
```

### Quiet Mode
Shows only errors and final summary:
```bash
python scripts/trigger_rss_fetch.py --quiet
```

---

## Usage Examples

### Test RSS Feed Fetching
```bash
# Normal output
python scripts/trigger_rss_fetch.py

# Verbose with detailed progress
python scripts/trigger_rss_fetch.py --verbose
```

### Test Classification for Podcast
```bash
# Use default podcast (ID=1)
python scripts/trigger_classification.py

# Specific podcast with verbose output
python scripts/trigger_classification.py --podcast-id 2 --verbose
```

### Test Episode Generation
```bash
# Generate episode for today
python scripts/trigger_episode_generation.py

# Generate for specific date
python scripts/trigger_episode_generation.py --podcast-id 1 --date 2025-11-09

# Verbose mode for debugging
python scripts/trigger_episode_generation.py --verbose
```

### Run Complete E2E Pipeline
```bash
# Full pipeline with default settings
python scripts/e2e_test_episode_pipeline.py

# Specific podcast and date
python scripts/e2e_test_episode_pipeline.py --podcast-id 1 --date 2025-11-09

# Verbose mode to see all progress
python scripts/e2e_test_episode_pipeline.py --verbose

# Quiet mode for automation
python scripts/e2e_test_episode_pipeline.py --quiet
```

---

## Integration with Docker

To run these scripts in the Docker environment:

```bash
# Enter the backend container
docker-compose exec backend bash

# Set DATABASE_URL (should already be set in container)
export DATABASE_URL="postgresql://podforger_user:podforger_password@db:5432/podforger_db"

# Run any script
python scripts/e2e_test_episode_pipeline.py --verbose
```

---

## Monitoring and Progress Tracking

### RSS Fetch Monitoring
- Polls `rss_fetch_jobs` table every 3 seconds
- Reports completion for each source
- Shows new/duplicate/error counts

### Classification Monitoring
- Polls `classification_jobs` table every 3 seconds
- Shows real-time progress percentage
- Reports relevant article counts

### Episode Generation Monitoring
- Polls `episodes` table every 3 seconds
- Logs each state transition
- Shows timing for each state

---

## Error Handling

All scripts:
- ✅ Print errors to stderr
- ✅ Return meaningful exit codes
- ✅ Show full tracebacks in verbose mode
- ✅ Provide actionable error messages
- ✅ Continue monitoring even if individual items fail

---

## Example Output

### RSS Fetch Summary
```
============================================================
RSS FEED FETCH SUMMARY
============================================================
Total sources:     5
Successful:        4
Failed:            1
------------------------------------------------------------
Articles fetched:  127
  - New:           103
  - Duplicate:     24
  - Errors:        0
------------------------------------------------------------
Duration:          45.2 seconds
============================================================
```

### Classification Summary
```
============================================================
ARTICLE CLASSIFICATION SUMMARY
============================================================
Podcast:           Tech News Daily (ID: 1)
Job ID:            42
Status:            COMPLETED
------------------------------------------------------------
Total articles:    103
Processed:         103
Relevant:          47
Failed:            0
Relevance rate:    45.6%
------------------------------------------------------------
Duration:          128.3 seconds
Avg per article:   1.25 seconds
============================================================
```

### Episode Generation Summary
```
============================================================
EPISODE GENERATION SUMMARY
============================================================
Podcast:           Tech News Daily (ID: 1)
Episode ID:        15
Episode Number:    15
Title:             Tech News - November 9, 2025
Status:            COMPLETED
------------------------------------------------------------
Topics:            5
Segments:          12
  - intro: 1
  - news: 1
  - topic: 5
  - outro: 1
Audio File:        episode_15_20251109.mp3
Duration:          14m 32s
File Size:         12.45 MB
Total Cost:        $0.1234
------------------------------------------------------------
Created:           2025-11-09 12:35:42 UTC
Completed:         2025-11-09 12:49:15 UTC
Generation Time:   13m 33s
============================================================
```

### E2E Pipeline Summary
```
============================================================
END-TO-END PIPELINE SUMMARY
============================================================

Phase 1: RSS Feed Retrieval
  Status:          ✓ SUCCESS
  Sources:         5
  New Articles:    103
  Duration:        45.2s

Phase 2: Article Classification
  Status:          ✓ SUCCESS
  Total Articles:  103
  Relevant:        47
  Duration:        128.3s

Phase 3: Episode Generation
  Status:          ✓ SUCCESS
  Episode ID:      15
  Episode Number:  15
  Topics:          5
  Segments:        12
  Audio Duration:  14m 32s
  Cost:            $0.1234
  Duration:        813.5s

------------------------------------------------------------
Total Pipeline Duration: 987.0s

============================================================
PIPELINE STATUS: ✓ SUCCESS - All phases completed
============================================================
```

---

## Troubleshooting

### "No module named 'sqlalchemy'"
- Scripts must be run in an environment with dependencies installed
- Use Docker container or virtual environment with requirements installed

### "DATABASE_URL environment variable not set"
- Set the DATABASE_URL environment variable before running
- Check connection string format is correct

### "No active RSS sources found"
- Verify RSS sources exist in database with `is_active = true`
- Check `rss_sources` table

### "No unclassified articles found"
- Run RSS fetch first to get articles
- Check that articles have `full_content` populated
- Verify lookback period (default 7 days)

### "Podcast not found"
- Verify podcast ID exists in `podcasts` table
- Use correct podcast ID parameter

---

## AI Agent Usage

These scripts are designed to be executed autonomously by AI agents:

- **No user input required** - All parameters via CLI flags
- **Clear exit codes** - Success/failure can be programmatically detected
- **Comprehensive error messages** - Errors printed to stderr
- **Progress monitoring** - Real-time status updates
- **Idempotent** - Safe to run multiple times
- **Self-contained** - No external dependencies beyond database

Example AI agent usage:
```python
import subprocess

# Run E2E pipeline
result = subprocess.run(
    ["python", "scripts/e2e_test_episode_pipeline.py", "--verbose"],
    env={"DATABASE_URL": "postgresql://..."},
    capture_output=True,
    text=True
)

if result.returncode == 0:
    print("✓ Pipeline succeeded")
else:
    print(f"✗ Pipeline failed with exit code {result.returncode}")
    print(result.stderr)
```

---

## Notes

- All scripts use **async database operations** for efficient I/O
- **Poll interval**: 3 seconds between status checks
- **No timeouts**: Scripts will wait until completion or failure
- **Transaction safety**: All database operations are properly committed
- **Connection pooling**: Async engine handles connection management

---

## Development

To modify these scripts:

1. **Add new monitoring**: Extend polling loops with additional queries
2. **Custom summaries**: Modify `print_summary()` functions
3. **Different output**: Adjust `Logger` class for custom formatting
4. **New exit codes**: Add to main function return values
5. **Additional phases**: Extend E2E script with new pipeline steps

---

## Related Documentation

- **Task Queue**: See `backend/app/models/task_queue.py`
- **Episode State Machine**: See `backend/app/models/episode.py`
- **Database Schema**: See `docs/db_datamodel.md`
- **Architecture**: See `docs/architecture.md`
