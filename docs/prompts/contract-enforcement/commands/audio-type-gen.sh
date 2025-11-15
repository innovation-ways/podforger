#!/bin/bash
# Type Generation Command for Audio API
# Contract: api-contracts/v1/audio-api.yaml
# Generated Types: frontend/src/types/api/audio.generated.ts

set -e  # Exit on error

echo "========================================="
echo "  Audio API - Type Generation"
echo "========================================="
echo ""

# Step 1: Validate OpenAPI Contract
echo "Step 1: Validating OpenAPI contract..."
npx @apidevtools/swagger-cli validate api-contracts/v1/audio-api.yaml
if [ $? -eq 0 ]; then
    echo "✅ Contract validation passed"
else
    echo "❌ Contract validation failed"
    exit 1
fi
echo ""

# Step 2: Generate TypeScript Types
echo "Step 2: Generating TypeScript types..."
npx openapi-typescript api-contracts/v1/audio-api.yaml \
  --output frontend/src/types/api/audio.generated.ts \
  --alphabetize \
  --empty-objects-unknown

if [ $? -eq 0 ]; then
    echo "✅ TypeScript types generated: frontend/src/types/api/audio.generated.ts"
else
    echo "❌ TypeScript type generation failed"
    exit 1
fi
echo ""

# Step 3: Verify Generated Files
echo "Step 3: Verifying generated files..."
if [ -f "frontend/src/types/api/audio.generated.ts" ]; then
    echo "✅ Generated TypeScript types exist"
    echo ""
    echo "Preview (first 40 lines):"
    echo "---"
    head -n 40 frontend/src/types/api/audio.generated.ts
    echo "..."
    echo "---"
else
    echo "❌ Generated TypeScript types not found"
    exit 1
fi
echo ""

# Step 4: Display Summary
echo "========================================="
echo "  Summary"
echo "========================================="
echo "✅ Contract validated: audio-api.yaml"
echo "✅ TypeScript types generated"
echo ""
echo "Generated Types:"
echo "  Request Types:"
echo "    - ConcatenateEpisodeRequest (crossfadeMs)"
echo ""
echo "  Response Types:"
echo "    - GenerateSegmentAudioResponse"
echo "    - GenerateEpisodeAudioResponse"
echo "    - ConcatenateEpisodeResponse"
echo "    - EpisodeAudioStatusResponse"
echo "    - SegmentAudioStatus (nested)"
echo ""
echo "  Error Types:"
echo "    - ErrorResponse"
echo ""
echo "Next Steps:"
echo "1. Review generated types: frontend/src/types/api/audio.generated.ts"
echo "2. Implement audio service: frontend/src/services/audioService.ts"
echo "3. Create UI components for audio controls and status"
echo "4. Run frontend TypeScript compiler: cd frontend && npm run typecheck"
echo ""
echo "========================================="
