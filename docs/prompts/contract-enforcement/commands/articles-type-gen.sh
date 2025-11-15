#!/bin/bash
# Type Generation Command for Articles API
# Contract: api-contracts/v1/articles-api.yaml
# Generated Types: frontend/src/types/api/articles.generated.ts

set -e  # Exit on error

echo "========================================="
echo "  Articles API - Type Generation"
echo "========================================="
echo ""

# Step 1: Validate OpenAPI Contract
echo "Step 1: Validating OpenAPI contract..."
npx @apidevtools/swagger-cli validate api-contracts/v1/articles-api.yaml
if [ $? -eq 0 ]; then
    echo "✅ Contract validation passed"
else
    echo "❌ Contract validation failed"
    exit 1
fi
echo ""

# Step 2: Generate TypeScript Types
echo "Step 2: Generating TypeScript types..."
npx openapi-typescript api-contracts/v1/articles-api.yaml \
  --output frontend/src/types/api/articles.generated.ts \
  --alphabetize \
  --empty-objects-unknown

if [ $? -eq 0 ]; then
    echo "✅ TypeScript types generated: frontend/src/types/api/articles.generated.ts"
else
    echo "❌ TypeScript type generation failed"
    exit 1
fi
echo ""

# Step 3: Verify Generated Files
echo "Step 3: Verifying generated files..."
if [ -f "frontend/src/types/api/articles.generated.ts" ]; then
    echo "✅ Generated TypeScript types exist"
    echo ""
    echo "Preview (first 50 lines):"
    echo "---"
    head -n 50 frontend/src/types/api/articles.generated.ts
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
echo "✅ Contract validated: articles-api.yaml"
echo "✅ TypeScript types generated"
echo ""
echo "Generated Types:"
echo "  Query Parameter Types:"
echo "    - GetUnclassifiedCountParams { podcastId: number }"
echo ""
echo "  Response Types:"
echo "    - UnclassifiedCountResponse { count: number }"
echo ""
echo "  Error Types:"
echo "    - ErrorResponse { detail: string }"
echo "    - ValidationErrorResponse { detail: ValidationError[] }"
echo ""
echo "Next Steps:"
echo "1. Review generated types: frontend/src/types/api/articles.generated.ts"
echo "2. Create API client: frontend/lib/api/articles.ts"
echo "3. Create React hook: frontend/lib/hooks/useUnclassifiedCount.ts"
echo "4. Update frontend code to use these types"
echo "5. Run frontend TypeScript compiler: cd frontend && npm run typecheck"
echo ""
echo "========================================="
