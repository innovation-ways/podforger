#!/bin/bash
set -e
npx @apidevtools/swagger-cli validate api-contracts/v1/articles-api.yaml
npx openapi-typescript api-contracts/v1/articles-api.yaml \
  --output frontend/src/types/api/articles.generated.ts --alphabetize
echo "✅ Articles types generated"
