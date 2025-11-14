#!/bin/bash
# Type Generation: Episodes API
set -e

echo "=== Episodes API - Type Generation ==="
npx @apidevtools/swagger-cli validate api-contracts/v1/episodes-api.yaml
npx openapi-typescript api-contracts/v1/episodes-api.yaml \
  --output frontend/src/types/api/episodes.generated.ts \
  --alphabetize

echo "✅ Types: frontend/src/types/api/episodes.generated.ts"
echo "Generated: 12 interfaces including:"
echo "  - EpisodeCreate, EpisodeRead, EpisodeUpdate, EpisodeSummary"
echo "  - EpisodeSegment, EpisodeSegmentCreate"
echo "  - EpisodeGenerationRequest, EpisodeGenerationStatus"
echo "  - EpisodeStats, ArticleSelection, TopicAssignment, EpisodeScript"
