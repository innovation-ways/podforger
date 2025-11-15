#!/bin/bash
set -e
npx @apidevtools/swagger-cli validate api-contracts/v1/content-areas-api.yaml
npx openapi-typescript api-contracts/v1/content-areas-api.yaml \
  --output frontend/src/types/api/content-areas.generated.ts --alphabetize
echo "✅ Content Areas types generated"
