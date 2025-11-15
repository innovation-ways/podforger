#!/bin/bash
# Type Generation Command for TTS Jobs API
# Contract: api-contracts/v1/tts-jobs-api.yaml
# Generated Types: frontend/src/types/api/tts-jobs.generated.ts

set -e  # Exit on error

echo "========================================="
echo "  TTS Jobs API - Type Generation"
echo "========================================="
echo ""

# Step 1: Validate OpenAPI Contract
echo "Step 1: Validating OpenAPI contract..."
npx @apidevtools/swagger-cli validate api-contracts/v1/tts-jobs-api.yaml
if [ $? -eq 0 ]; then
    echo "✅ Contract validation passed"
else
    echo "❌ Contract validation failed"
    exit 1
fi
echo ""

# Step 2: Generate TypeScript Types
echo "Step 2: Generating TypeScript types..."
npx openapi-typescript api-contracts/v1/tts-jobs-api.yaml \
  --output frontend/src/types/api/tts-jobs.generated.ts \
  --alphabetize \
  --empty-objects-unknown

if [ $? -eq 0 ]; then
    echo "✅ TypeScript types generated: frontend/src/types/api/tts-jobs.generated.ts"
else
    echo "❌ TypeScript type generation failed"
    exit 1
fi
echo ""

# Step 3: Verify Generated Files
echo "Step 3: Verifying generated files..."
if [ -f "frontend/src/types/api/tts-jobs.generated.ts" ]; then
    echo "✅ Generated TypeScript types exist"
    echo ""
    echo "Preview (first 50 lines):"
    echo "---"
    head -n 50 frontend/src/types/api/tts-jobs.generated.ts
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
echo "✅ Contract validated: tts-jobs-api.yaml"
echo "✅ TypeScript types generated"
echo ""
echo "Generated Types:"
echo "  Request Types:"
echo "    - CreateTTSJobRequest"
echo "      * segmentId: number"
echo "      * scriptText: string"
echo "      * voiceFiles: string[]"
echo "      * numSpeakers: number (1-4)"
echo "      * languageCode?: string (default: 'en')"
echo ""
echo "  Response Types:"
echo "    - CreateTTSJobResponse"
echo "      * jobId: number"
echo "      * status: 'pending'"
echo "      * message: string"
echo ""
echo "    - TTSJobResponse (Complete job status)"
echo "      * jobId: number"
echo "      * segmentId: number"
echo "      * status: 'pending' | 'processing' | 'completed' | 'failed'"
echo "      * audioFilePath: string | null"
echo "      * audioDurationSeconds: number | null"
echo "      * audioFileSizeBytes: number | null"
echo "      * errorMessage: string | null"
echo "      * retryCount: number"
echo "      * maxRetries: number"
echo "      * submittedAt: string (ISO 8601)"
echo "      * startedAt: string | null"
echo "      * completedAt: string | null"
echo "      * processingTimeSeconds: number | null"
echo ""
echo "    - RetryJobResponse"
echo "      * jobId: number"
echo "      * status: 'pending'"
echo "      * message: string"
echo ""
echo "    - ListTTSJobsResponse (Pagination)"
echo "      * jobs: TTSJobResponse[]"
echo "      * total: number"
echo "      * page: number"
echo "      * pageSize: number"
echo "      * totalPages: number"
echo ""
echo "  Error Types:"
echo "    - ErrorResponse"
echo "      * detail: string"
echo ""
echo "Next Steps:"
echo "1. Review generated types: frontend/src/types/api/tts-jobs.generated.ts"
echo "2. Create TTS Jobs API client: frontend/src/lib/api/tts-jobs.ts"
echo "3. Implement frontend components using generated types"
echo "4. Run frontend TypeScript compiler: cd frontend && npm run typecheck"
echo ""
echo "========================================="
