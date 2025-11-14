#!/bin/bash
# Type Generation: Podcasts Core API
set -e

echo "=== Podcasts Core API - Type Generation ==="
npx @apidevtools/swagger-cli validate api-contracts/v1/podcasts-core-api.yaml
npx openapi-typescript api-contracts/v1/podcasts-core-api.yaml \
  --output frontend/src/types/api/podcasts-core.generated.ts \
  --alphabetize

echo "✅ Types: frontend/src/types/api/podcasts-core.generated.ts"
echo "Generated: PodcastCreate, PodcastRead, PodcastUpdate, PodcastSummary, PodcastStats"
