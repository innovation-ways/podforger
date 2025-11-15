#!/bin/bash
set -e
npx @apidevtools/swagger-cli validate api-contracts/v1/podcasts-enhanced-api.yaml
npx openapi-typescript api-contracts/v1/podcasts-enhanced-api.yaml \
  --output frontend/src/types/api/podcasts-enhanced.generated.ts --alphabetize
echo "✅ Podcasts Enhanced types generated"
