# AI Agent Prompt: Update RSS Sources API Backend Pydantic Models

**Contract**: `api-contracts/v1/rss-sources-api.yaml`

## Key Field Mappings
- `rss_id` → `rssId`
- `feed_url` → `feedUrl`
- `source_name` → `sourceName`
- `fetch_interval_minutes` → `fetchIntervalMinutes`
- `is_active` → `isActive`
- `last_fetched_date` → `lastFetchedDate`
- `last_fetch_status` → `lastFetchStatus`
- `created_date` → `createdDate`

## Files to Update
- `backend/app/schemas/rss_source.py`

## Reference
- **Report**: `docs/reports/contract-extraction/rss-sources-backend-updates.md`
