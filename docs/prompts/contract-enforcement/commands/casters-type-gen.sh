#!/bin/bash
set -e
npx @apidevtools/swagger-cli validate api-contracts/v1/casters-api.yaml
npx openapi-typescript api-contracts/v1/casters-api.yaml \
  --output frontend/src/types/api/casters.generated.ts --alphabetize
echo "✅ Casters types generated"
