#!/bin/bash
set -e
npx @apidevtools/swagger-cli validate api-contracts/v1/schedules-api.yaml
npx openapi-typescript api-contracts/v1/schedules-api.yaml \
  --output frontend/src/types/api/schedules.generated.ts --alphabetize
echo "✅ Schedules types generated"
