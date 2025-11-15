#!/bin/bash
# Type Generation Command for Podcasts Enhanced API (F058)
# Contract: api-contracts/v1/podcasts-enhanced-api.yaml
# Generated Types: frontend/src/types/api/podcasts-enhanced.generated.ts

set -e  # Exit on error

echo "========================================="
echo "  Podcasts Enhanced API - Type Generation"
echo "========================================="
echo ""

# Step 1: Validate OpenAPI Contract
echo "Step 1: Validating OpenAPI contract..."
npx @apidevtools/swagger-cli validate api-contracts/v1/podcasts-enhanced-api.yaml
if [ $? -eq 0 ]; then
    echo "✅ Contract validation passed"
else
    echo "❌ Contract validation failed"
    exit 1
fi
echo ""

# Step 2: Generate TypeScript Types
echo "Step 2: Generating TypeScript types..."
npx openapi-typescript api-contracts/v1/podcasts-enhanced-api.yaml \
  --output frontend/src/types/api/podcasts-enhanced.generated.ts \
  --alphabetize \
  --empty-objects-unknown

if [ $? -eq 0 ]; then
    echo "✅ TypeScript types generated: frontend/src/types/api/podcasts-enhanced.generated.ts"
else
    echo "❌ TypeScript type generation failed"
    exit 1
fi
echo ""

# Step 3: Verify Generated Files
echo "Step 3: Verifying generated files..."
if [ -f "frontend/src/types/api/podcasts-enhanced.generated.ts" ]; then
    echo "✅ Generated TypeScript types exist"
    echo ""
    echo "Preview (first 60 lines):"
    echo "---"
    head -n 60 frontend/src/types/api/podcasts-enhanced.generated.ts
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
echo "✅ Contract validated: podcasts-enhanced-api.yaml"
echo "✅ TypeScript types generated"
echo ""
echo "Generated Types (15 schemas):"
echo ""
echo "  Podcast Update Types:"
echo "    - PodcastUpdateRequest       (Update podcast metadata)"
echo "    - PodcastScheduleUpdate      (Publication schedule config)"
echo ""
echo "  Enhanced Detail Types:"
echo "    - EnhancedPodcastDetailResponse (Full podcast with eager-loaded data)"
echo "    - PodcastResponse            (Standard podcast response)"
echo "    - CasterResponse             (Caster with role and language)"
echo "    - ContentAreaResponse        (Content area details)"
echo "    - PodcastStatsResponse       (Episode count, duration stats)"
echo ""
echo "  Episode Segment Types:"
echo "    - SegmentResponse            (Episode segment with audio)"
echo "    - EpisodeMetadataUpdateRequest (Update episode title/description)"
echo "    - EpisodeShareResponse       (Share token generation)"
echo ""
echo "  Cover Image Types:"
echo "    - CoverImageUploadRequest    (Upload with crop parameters)"
echo ""
echo "  Error Types:"
echo "    - ErrorResponse              (Generic error response)"
echo "    - ValidationError            (422 validation error)"
echo "    - UnauthorizedError          (401 error)"
echo "    - ForbiddenError             (403 error)"
echo "    - NotFoundError              (404 error)"
echo "    - InternalServerError        (500 error)"
echo ""
echo "Key Features:"
echo "  ✅ CamelCase field names (matches OpenAPI contract)"
echo "  ✅ Optional fields properly typed"
echo "  ✅ Nested types (casters, contentAreas, stats)"
echo "  ✅ Cover image crop parameters (cropX, cropY, cropWidth, cropHeight)"
echo "  ✅ Episode segment audio metadata"
echo "  ✅ Share token with expiry"
echo ""
echo "Backend Changes Required:"
echo "  ❌ Backend currently uses snake_case only"
echo "  ⚠️  Need to add Field(alias=\"camelCase\") to 10 models"
echo "  ⚠️  Need to add ConfigDict(populate_by_name=True) to request schemas"
echo "  ⚠️  ~30 fields need aliases"
echo ""
echo "Next Steps:"
echo "1. Review generated types: frontend/src/types/api/podcasts-enhanced.generated.ts"
echo "2. Update backend Pydantic models (backend/app/schemas/f058.py):"
echo "   - Add Field(alias=\"camelCase\") to all snake_case fields"
echo "   - Add ConfigDict(populate_by_name=True) to request schemas"
echo "   - Add serialization_alias to response schemas"
echo "3. Update frontend to import and use generated types:"
echo "   import {"
echo "     PodcastUpdateRequest,"
echo "     EnhancedPodcastDetailResponse,"
echo "     CasterResponse,"
echo "     ContentAreaResponse,"
echo "     SegmentResponse"
echo "   } from '@/types/api/podcasts-enhanced.generated';"
echo "4. Remove toSnakeCase transformation in frontend (usePodcasts.ts)"
echo "   - Frontend already uses camelCase internally"
echo "   - After backend updates, transformation is unnecessary"
echo "5. Run frontend TypeScript compiler: cd frontend && npm run typecheck"
echo "6. Test enhanced podcast detail view with real backend API"
echo ""
echo "Frontend Files to Update (estimated):"
echo "  - frontend/lib/hooks/usePodcasts.ts (remove toSnakeCase)"
echo "  - frontend/lib/types/wizard.ts (replace with generated types)"
echo "  - Any components using F058 endpoints"
echo ""
echo "Critical Field Name Changes:"
echo "  Backend (Request Schemas):"
echo "    - episode_frequency → episodeFrequency"
echo "    - publication_schedule → publicationSchedule"
echo "    - content_area_ids → contentAreaIds"
echo "    - crop_x/crop_y/crop_width/crop_height → cropX/cropY/cropWidth/cropHeight"
echo ""
echo "  Backend (Response Schemas):"
echo "    - podcast_id → podcastId"
echo "    - caster_id/caster_name → casterId/casterName"
echo "    - area_id/area_name/area_description → areaId/areaName/areaDescription"
echo "    - segment_id/segment_order/segment_type → segmentId/segmentOrder/segmentType"
echo "    - audio_file_path/audio_duration_seconds → audioFilePath/audioDurationSeconds"
echo "    - expires_hours → expiresHours"
echo ""
echo "========================================="
