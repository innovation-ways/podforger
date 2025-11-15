#!/bin/bash
set -e
npx @apidevtools/swagger-cli validate api-contracts/v1/episodes-api.yaml
npx openapi-typescript api-contracts/v1/episodes-api.yaml \
  --output frontend/src/types/api/episodes.generated.ts --alphabetize
echo "✅ Types generated"
