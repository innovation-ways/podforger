# AI Agent Prompt: Update Articles API Backend Pydantic Models

**Contract**: `api-contracts/v1/articles-api.yaml`

## Key Field Mappings
- `article_id` → `articleId`
- `rss_id` → `rssId`
- `article_title` → `articleTitle`
- `article_url` → `articleUrl`
- `published_date` → `publishedDate`
- `fetched_date` → `fetchedDate`
- `full_content` → `fullContent`
- `is_classified` → `isClassified`
- `is_relevant` → `isRelevant`

## Files to Update
- `backend/app/schemas/article.py`

## Reference
- **Report**: `docs/reports/contract-extraction/articles-backend-updates.md`
