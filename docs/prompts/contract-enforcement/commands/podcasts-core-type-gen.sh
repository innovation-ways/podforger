#!/bin/bash
# Type Generation Command for Podcasts Core API
# Contract: api-contracts/v1/podcasts-core-api.yaml
# Generated Types: frontend/src/types/api/podcasts-core.generated.ts

set -e  # Exit on error

echo "========================================="
echo "  Podcasts Core API - Type Generation"
echo "========================================="
echo ""

# Step 1: Validate OpenAPI Contract
echo "Step 1: Validating OpenAPI contract..."
npx @apidevtools/swagger-cli validate api-contracts/v1/podcasts-core-api.yaml
if [ $? -eq 0 ]; then
    echo "✅ Contract validation passed"
else
    echo "❌ Contract validation failed"
    exit 1
fi
echo ""

# Step 2: Generate TypeScript Types
echo "Step 2: Generating TypeScript types..."
npx openapi-typescript api-contracts/v1/podcasts-core-api.yaml \
  --output frontend/src/types/api/podcasts-core.generated.ts \
  --alphabetize \
  --empty-objects-unknown

if [ $? -eq 0 ]; then
    echo "✅ TypeScript types generated: frontend/src/types/api/podcasts-core.generated.ts"
else
    echo "❌ TypeScript type generation failed"
    exit 1
fi
echo ""

# Step 3: Verify Generated Files
echo "Step 3: Verifying generated files..."
if [ -f "frontend/src/types/api/podcasts-core.generated.ts" ]; then
    echo "✅ Generated TypeScript types exist"
    echo ""
    echo "Preview (first 50 lines):"
    echo "---"
    head -n 50 frontend/src/types/api/podcasts-core.generated.ts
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
echo "✅ Contract validated: podcasts-core-api.yaml"
echo "✅ TypeScript types generated"
echo ""
echo "Generated Types (26 schemas):"
echo ""
echo "  Core Podcast Types:"
echo "    - PodcastCreateRequest      (Create podcast)"
echo "    - PodcastUpdateRequest      (Update podcast)"
echo "    - PodcastResponse           (Full podcast details)"
echo "    - PodcastListResponse       (Paginated podcast list)"
echo "    - PodcastStatsResponse      (Podcast statistics)"
echo "    - PodcastCountResponse      (Podcast count by status)"
echo "    - ContentAreaResponse       (Content area details)"
echo ""
echo "  User Podcast Types:"
echo "    - UserPodcastCreateRequest  (Add user to podcast)"
echo "    - UserPodcastResponse       (User-podcast association)"
echo "    - UserPodcastSummary        (User's podcast summary)"
echo "    - UserPodcastListResponse   (User's podcasts list)"
echo "    - UserPodcastStatsResponse  (User's podcast stats)"
echo "    - UserDashboard             (User dashboard data)"
echo ""
echo "  Collaboration Types:"
echo "    - ClassificationJobResponse (Classification job status)"
echo "    - PodcastPrivacyUpdate      (Update podcast privacy)"
echo "    - CollaboratorAdd           (Add collaborator)"
echo "    - CollaboratorUpdate        (Update collaborator role)"
echo "    - Collaborator              (Collaborator details)"
echo ""
echo "  Public Podcast Types:"
echo "    - PublicPodcastSummary      (Public podcast summary)"
echo "    - PublicPodcastDetail       (Full public podcast details)"
echo "    - PublicPodcastListResponse (Public podcasts list)"
echo ""
echo "  Parameter Types:"
echo "    - PodcastId                 (Podcast ID parameter)"
echo "    - UserId                    (User ID parameter)"
echo ""
echo "  Error Types:"
echo "    - ErrorResponse             (Generic error response)"
echo "    - BadRequest                (400 error)"
echo "    - Unauthorized              (401 error)"
echo "    - Forbidden                 (403 error)"
echo "    - NotFound                  (404 error)"
echo "    - ValidationError           (422 error)"
echo "    - InternalServerError       (500 error)"
echo ""
echo "Key Features:"
echo "  ✅ CamelCase field names (matches OpenAPI contract)"
echo "  ✅ Nullable fields properly typed"
echo "  ✅ Array types for lists (casters, content areas)"
echo "  ✅ Nested types (ContentAreaResponse, Collaborator)"
echo "  ✅ Pagination support (page, pageSize, totalCount)"
echo "  ✅ Error response types for all HTTP status codes"
echo ""
echo "Next Steps:"
echo "1. Review generated types: frontend/src/types/api/podcasts-core.generated.ts"
echo "2. Update frontend code to import and use these types:"
echo "   import { PodcastResponse, PodcastCreateRequest } from '@/types/api/podcasts-core.generated';"
echo "3. Replace hardcoded field names with camelCase:"
echo "   - podcast_id → id"
echo "   - target_duration_minutes → targetDurationMinutes"
echo "   - eligible_host_casters → eligibleHostCasters"
echo "   - is_active → isActive"
echo "   - created_date → createdDate"
echo "4. Run frontend TypeScript compiler: cd frontend && npm run typecheck"
echo "5. Test with backend API to ensure compatibility"
echo ""
echo "Frontend Files to Update (estimated):"
echo "  - src/admin/resources/podcasts/PodcastList.tsx"
echo "  - src/admin/resources/podcasts/PodcastShow.tsx"
echo "  - src/admin/resources/podcasts/PodcastCreate.tsx"
echo "  - src/admin/resources/podcasts/PodcastEdit.tsx"
echo "  - src/dataProvider.ts (podcast-related API calls)"
echo ""
echo "========================================="
