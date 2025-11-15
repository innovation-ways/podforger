#!/bin/bash
set -e
npx @apidevtools/swagger-cli validate api-contracts/v1/audio-api.yaml
npx openapi-typescript api-contracts/v1/audio-api.yaml \
  --output frontend/src/types/api/audio.generated.ts --alphabetize
echo "✅ Audio types generated"
