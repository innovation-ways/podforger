#!/bin/bash
set -e
npx @apidevtools/swagger-cli validate api-contracts/v1/topics-api.yaml
npx openapi-typescript api-contracts/v1/topics-api.yaml \
  --output frontend/src/types/api/topics.generated.ts --alphabetize
echo "✅ Topics types generated"
