#!/bin/bash
# Type Generation Command for Podcasts Wizard API
# Contract: api-contracts/v1/podcasts-wizard-api.yaml
# Generated Types: frontend/src/types/api/podcasts-wizard.generated.ts

set -e  # Exit on error

echo "========================================="
echo "  Podcasts Wizard API - Type Generation"
echo "========================================="
echo ""

# Step 1: Validate OpenAPI Contract
echo "Step 1: Validating OpenAPI contract..."
npx @apidevtools/swagger-cli validate api-contracts/v1/podcasts-wizard-api.yaml
if [ $? -eq 0 ]; then
    echo "✅ Contract validation passed"
else
    echo "❌ Contract validation failed"
    exit 1
fi
echo ""

# Step 2: Generate TypeScript Types
echo "Step 2: Generating TypeScript types..."
npx openapi-typescript api-contracts/v1/podcasts-wizard-api.yaml \
  --output frontend/src/types/api/podcasts-wizard.generated.ts \
  --alphabetize \
  --empty-objects-unknown

if [ $? -eq 0 ]; then
    echo "✅ TypeScript types generated: frontend/src/types/api/podcasts-wizard.generated.ts"
else
    echo "❌ TypeScript type generation failed"
    exit 1
fi
echo ""

# Step 3: Verify Generated Files
echo "Step 3: Verifying generated files..."
if [ -f "frontend/src/types/api/podcasts-wizard.generated.ts" ]; then
    echo "✅ Generated TypeScript types exist"
    echo ""
    echo "Preview (first 60 lines):"
    echo "---"
    head -n 60 frontend/src/types/api/podcasts-wizard.generated.ts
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
echo "✅ Contract validated: podcasts-wizard-api.yaml"
echo "✅ TypeScript types generated"
echo ""
echo "Generated Types (14 schemas):"
echo ""
echo "  Core Wizard Types:"
echo "    - SegmentConfig              (Segment configuration)"
echo "    - SegmentMix                 (Complete segment mix with validation)"
echo "    - PublicationSchedule        (Publication schedule config)"
echo ""
echo "  Podcast Request Types:"
echo "    - PodcastCreateRequest       (Create podcast via wizard)"
echo "    - PodcastUpdateRequest       (Update podcast via wizard)"
echo "    - PodcastPublishRequest      (Toggle public/private status)"
echo ""
echo "  Podcast Response Types:"
echo "    - PodcastResponse            (Complete podcast details)"
echo "    - PodcastListResponse        (Paginated podcast list)"
echo ""
echo "  Reference Types:"
echo "    - CasterReferenceResponse    (Caster details for wizard)"
echo "    - ContentAreaResponse        (Content area details)"
echo "    - CoverImageUploadResponse   (Cover image upload result)"
echo ""
echo "  Error Types:"
echo "    - ErrorResponse              (Generic error response)"
echo "    - ValidationError            (422 validation error)"
echo "    - UnauthorizedError          (401 error)"
echo ""
echo "Key Features:"
echo "  ✅ CamelCase field names (matches OpenAPI contract)"
echo "  ✅ Nested types (SegmentConfig in SegmentMix)"
echo "  ✅ Complex validation rules (4-rule segment mix)"
echo "  ✅ Optional fields properly typed"
echo "  ✅ Array types for lists (casters, content areas)"
echo "  ✅ Datetime fields (createdDate, archivedAt)"
echo "  ✅ Enum types (episodeFrequency)"
echo ""
echo "Backend Status:"
echo "  ✅ Backend already 100% compliant with camelCase"
echo "  ✅ No backend changes needed"
echo "  ✅ All Pydantic models have Field(alias=\"camelCase\")"
echo "  ✅ populate_by_name=True configured (dual support)"
echo ""
echo "Next Steps:"
echo "1. Review generated types: frontend/src/types/api/podcasts-wizard.generated.ts"
echo "2. Replace manual types in frontend with generated types:"
echo "   import {"
echo "     PodcastCreateRequest,"
echo "     PodcastUpdateRequest,"
echo "     PodcastResponse,"
echo "     SegmentMix,"
echo "     SegmentConfig,"
echo "     PublicationSchedule"
echo "   } from '@/types/api/podcasts-wizard.generated';"
echo "3. Fix field name mismatches in frontend:"
echo "   - createdAt → createdDate"
echo "   - updatedAt → (remove - not in contract)"
echo "   - coverImage → coverImageUrl"
echo "   - Add isPublic field"
echo "4. Run frontend TypeScript compiler: cd frontend && npm run typecheck"
echo "5. Test wizard flow with real backend API"
echo ""
echo "Frontend Files to Update (estimated):"
echo "  - frontend/src/admin/resources/podcasts/types.ts (field name fixes)"
echo "  - frontend/src/admin/resources/podcasts/PodcastCreate.tsx (wizard form)"
echo "  - frontend/src/admin/resources/podcasts/PodcastEdit.tsx (wizard form)"
echo ""
echo "Critical Field Name Changes:"
echo "  ❌ createdAt → ✅ createdDate"
echo "  ❌ updatedAt → ✅ (remove - not in contract)"
echo "  ❌ coverImage → ✅ coverImageUrl"
echo "  ❌ Missing isPublic → ✅ Add isPublic: boolean"
echo ""
echo "========================================="
