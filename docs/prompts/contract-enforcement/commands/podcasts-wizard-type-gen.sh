#!/bin/bash
set -e
npx @apidevtools/swagger-cli validate api-contracts/v1/podcasts-wizard-api.yaml
npx openapi-typescript api-contracts/v1/podcasts-wizard-api.yaml \
  --output frontend/src/types/api/podcasts-wizard.generated.ts --alphabetize
echo "✅ Podcasts Wizard types generated"
