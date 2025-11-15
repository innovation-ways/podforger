#!/bin/bash
# Type Generation Command for Admin API
# Contract: api-contracts/v1/admin-api.yaml
# Generated Types: frontend/src/types/api/admin.generated.ts

set -e  # Exit on error

echo "========================================="
echo "  Admin API - Type Generation"
echo "========================================="
echo ""

# Step 1: Validate OpenAPI Contract
echo "Step 1: Validating OpenAPI contract..."
npx @apidevtools/swagger-cli validate api-contracts/v1/admin-api.yaml
if [ $? -eq 0 ]; then
    echo "✅ Contract validation passed"
else
    echo "❌ Contract validation failed"
    exit 1
fi
echo ""

# Step 2: Generate TypeScript Types
echo "Step 2: Generating TypeScript types..."
npx openapi-typescript api-contracts/v1/admin-api.yaml \
  --output frontend/src/types/api/admin.generated.ts \
  --alphabetize \
  --empty-objects-unknown

if [ $? -eq 0 ]; then
    echo "✅ TypeScript types generated: frontend/src/types/api/admin.generated.ts"
else
    echo "❌ TypeScript type generation failed"
    exit 1
fi
echo ""

# Step 3: Verify Generated Files
echo "Step 3: Verifying generated files..."
if [ -f "frontend/src/types/api/admin.generated.ts" ]; then
    echo "✅ Generated TypeScript types exist"
    echo ""
    echo "Preview (first 60 lines):"
    echo "---"
    head -n 60 frontend/src/types/api/admin.generated.ts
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
echo "✅ Contract validated: admin-api.yaml"
echo "✅ TypeScript types generated"
echo ""
echo "Generated Types Categories:"
echo ""
echo "  Dashboard Types:"
echo "    - DashboardStatsResponse"
echo "    - TaskQueueStats"
echo "    - EpisodeStats"
echo "    - ActivityEntry"
echo "    - RecentActivityResponse"
echo "    - QuickActionResponse"
echo "    - EpisodeTrendData"
echo "    - TaskBreakdownData"
echo "    - UserGrowthData"
echo ""
echo "  Analytics Types:"
echo "    - ProviderCostBreakdown"
echo "    - LLMCostsResponse"
echo "    - EpisodeStatusCount"
echo "    - EpisodeStatisticsResponse"
echo "    - RSSSourceHealth"
echo "    - RssHealthResponse"
echo "    - UserGrowthDataPoint"
echo "    - UserActivityResponse"
echo ""
echo "  Task Queue Types:"
echo "    - TaskQueueResponse"
echo "    - TaskQueueListResponse"
echo "    - TaskQueueCancelRequest"
echo "    - TaskQueueCancelResponse"
echo "    - TaskQueueRetryRequest"
echo "    - TaskQueueRetryResponse"
echo "    - ScheduledTaskResponse"
echo "    - ScheduledTaskListResponse"
echo "    - ScheduledTaskCreateRequest"
echo "    - ScheduledTaskUpdateRequest"
echo "    - ScheduledTaskTestExecuteResponse"
echo ""
echo "  Audit & Security Types:"
echo "    - AuditLogUserInfo"
echo "    - AuditLogResponse"
echo "    - AuditLogListResponse"
echo "    - AuditLogExportRequest"
echo "    - SecurityEventResponse"
echo "    - SecurityEventListResponse"
echo "    - SecurityEventResolveRequest"
echo ""
echo "  Launch Process Types:"
echo "    - RSSFetchRequest"
echo "    - RSSFetchResponse"
echo "    - ClassificationRequest"
echo "    - ClassificationResponse"
echo "    - EpisodeGenerationRequest"
echo "    - EpisodeGenerationResponse"
echo "    - RSSSourceInfo"
echo "    - PodcastInfo"
echo ""
echo "  Resource Admin Types:"
echo "    - PodcastAdminCreateRequest"
echo "    - PodcastAdminUpdateRequest"
echo "    - PodcastAdminResponse"
echo "    - EpisodeCreateRequest"
echo "    - EpisodeUpdateRequest"
echo "    - EpisodeResponse"
echo "    - StateTransitionRequest"
echo "    - StateTransitionResponse"
echo "    - BulkDeleteRequest"
echo "    - BulkStateUpdateRequest"
echo "    - BulkOperationResponse"
echo ""
echo "  Error Types:"
echo "    - ErrorResponse"
echo ""
echo "Next Steps:"
echo "1. Review generated types: frontend/src/types/api/admin.generated.ts"
echo "2. Update frontend code to import and use these types"
echo "3. Run frontend TypeScript compiler: cd frontend && npm run typecheck"
echo "4. Update dataProvider to use camelCase field names"
echo "5. Update all admin resource components (dashboard, analytics, task-queue, etc.)"
echo ""
echo "========================================="
