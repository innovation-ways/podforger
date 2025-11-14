#!/bin/bash
# Type Generation: Casters API
set -e

echo "=== Casters API - Type Generation ==="
npx @apidevtools/swagger-cli validate api-contracts/v1/casters-api.yaml
npx openapi-typescript api-contracts/v1/casters-api.yaml \
  --output frontend/src/types/api/casters.generated.ts \
  --alphabetize

echo "✅ Types: frontend/src/types/api/casters.generated.ts"
echo "Generated: CasterCreate, CasterRead, CasterUpdate, VoicePreview, etc."
