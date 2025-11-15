#!/bin/bash
# Type Generation Command for RSS Sources API
# Contract: api-contracts/v1/rss-sources-api.yaml
# Generated Types: frontend/src/types/api/rss-sources.generated.ts

set -e  # Exit on error

echo "========================================="
echo "  RSS Sources API - Type Generation"
echo "========================================="
echo ""

# Step 1: Validate OpenAPI Contract
echo "Step 1: Validating OpenAPI contract..."
npx @apidevtools/swagger-cli validate api-contracts/v1/rss-sources-api.yaml
if [ $? -eq 0 ]; then
    echo "✅ Contract validation passed"
else
    echo "❌ Contract validation failed"
    exit 1
fi
echo ""

# Step 2: Generate TypeScript Types
echo "Step 2: Generating TypeScript types..."
npx openapi-typescript api-contracts/v1/rss-sources-api.yaml \
  --output frontend/src/types/api/rss-sources.generated.ts \
  --alphabetize \
  --empty-objects-unknown

if [ $? -eq 0 ]; then
    echo "✅ TypeScript types generated: frontend/src/types/api/rss-sources.generated.ts"
else
    echo "❌ TypeScript type generation failed"
    exit 1
fi
echo ""

# Step 3: Verify Generated Files
echo "Step 3: Verifying generated files..."
if [ -f "frontend/src/types/api/rss-sources.generated.ts" ]; then
    echo "✅ Generated TypeScript types exist"
    echo ""
    echo "Preview (first 40 lines):"
    echo "---"
    head -n 40 frontend/src/types/api/rss-sources.generated.ts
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
echo "✅ Contract validated: rss-sources-api.yaml"
echo "✅ TypeScript types generated"
echo ""
echo "Generated Types:"
echo "  Request Types:"
echo "    - RssSourceCreateRequest"
echo "    - RssSourceUpdateRequest"
echo ""
echo "  Response Types:"
echo "    - RssSourceResponse"
echo "    - RssSourceList"
echo "    - AdminRssSourceList"
echo ""
echo "  Action Types:"
echo "    - ManualFetchResponse"
echo "    - FetchAllResponse"
echo ""
echo "  Error Types:"
echo "    - ErrorResponse"
echo ""
echo "Next Steps:"
echo "1. Review generated types: frontend/src/types/api/rss-sources.generated.ts"
echo "2. Update frontend code to import and use these types"
echo "3. Run frontend TypeScript compiler: cd frontend && npm run typecheck"
echo ""
echo "========================================="
