#!/bin/bash
set -e
npx @apidevtools/swagger-cli validate api-contracts/v1/llm-configs-api.yaml
npx openapi-typescript api-contracts/v1/llm-configs-api.yaml \
  --output frontend/src/types/api/llm-configs.generated.ts --alphabetize
echo "✅ LLM Configs types generated"
