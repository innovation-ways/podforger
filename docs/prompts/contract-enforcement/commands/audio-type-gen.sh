#!/bin/bash
# Type Generation: Audio API
set -e

echo "=== Audio API - Type Generation ==="
npx @apidevtools/swagger-cli validate api-contracts/v1/audio-api.yaml
npx openapi-typescript api-contracts/v1/audio-api.yaml \
  --output frontend/src/types/api/audio.generated.ts \
  --alphabetize

echo "✅ Types: frontend/src/types/api/audio.generated.ts"
echo "Generated: AudioFileMetadata, AudioProcessingJob, AudioProcessingStatus, etc."
