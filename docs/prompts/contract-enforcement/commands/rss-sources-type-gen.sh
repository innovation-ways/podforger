#!/bin/bash
set -e
npx @apidevtools/swagger-cli validate api-contracts/v1/rss-sources-api.yaml
npx openapi-typescript api-contracts/v1/rss-sources-api.yaml \
  --output frontend/src/types/api/rss-sources.generated.ts --alphabetize
echo "✅ RSS Sources types generated"
