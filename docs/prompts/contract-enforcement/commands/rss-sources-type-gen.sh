#!/bin/bash
# Type Generation: RSS Sources API
set -e

echo "=== RSS Sources API - Type Generation ==="
npx @apidevtools/swagger-cli validate api-contracts/v1/rss-sources-api.yaml
npx openapi-typescript api-contracts/v1/rss-sources-api.yaml \
  --output frontend/src/types/api/rss-sources.generated.ts \
  --alphabetize

echo "✅ Types: frontend/src/types/api/rss-sources.generated.ts"
echo "Generated: RSSSourceCreate, RSSSourceRead, RSSSourceUpdate, RSSFetchJob, etc."
