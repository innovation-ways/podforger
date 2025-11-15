#!/bin/bash
set -e
npx @apidevtools/swagger-cli validate api-contracts/v1/tts-jobs-api.yaml
npx openapi-typescript api-contracts/v1/tts-jobs-api.yaml \
  --output frontend/src/types/api/tts-jobs.generated.ts --alphabetize
echo "✅ TTS Jobs types generated"
