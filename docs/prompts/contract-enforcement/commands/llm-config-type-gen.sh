#!/bin/bash
# Type Generation Command for LLM Configurations API
# Contract: api-contracts/v1/llm-configs-api.yaml
# Generated Types: frontend/src/types/api/llm-configs.generated.ts

set -e  # Exit on error

echo "========================================="
echo "  LLM Configurations API - Type Generation"
echo "========================================="
echo ""

# Step 1: Validate OpenAPI Contract
echo "Step 1: Validating OpenAPI contract..."
npx @apidevtools/swagger-cli validate api-contracts/v1/llm-configs-api.yaml
if [ $? -eq 0 ]; then
    echo "✅ Contract validation passed"
else
    echo "❌ Contract validation failed"
    exit 1
fi
echo ""

# Step 2: Generate TypeScript Types
echo "Step 2: Generating TypeScript types..."
npx openapi-typescript api-contracts/v1/llm-configs-api.yaml \
  --output frontend/src/types/api/llm-configs.generated.ts \
  --alphabetize \
  --empty-objects-unknown

if [ $? -eq 0 ]; then
    echo "✅ TypeScript types generated: frontend/src/types/api/llm-configs.generated.ts"
else
    echo "❌ TypeScript type generation failed"
    exit 1
fi
echo ""

# Step 3: Verify Generated Files
echo "Step 3: Verifying generated files..."
if [ -f "frontend/src/types/api/llm-configs.generated.ts" ]; then
    echo "✅ Generated TypeScript types exist"
    echo ""
    echo "Preview (first 40 lines):"
    echo "---"
    head -n 40 frontend/src/types/api/llm-configs.generated.ts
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
echo "✅ Contract validated: llm-configs-api.yaml"
echo "✅ TypeScript types generated"
echo ""
echo "Generated Types:"
echo "  LLM Configuration Types:"
echo "    - LLMConfigCreateRequest"
echo "    - LLMConfigUpdateRequest"
echo "    - LLMConfigResponse"
echo "    - LLMConfigList"
echo ""
echo "  User-Facing Endpoints:"
echo "    - POST /api/v1/llm-configs - Create config"
echo "    - GET /api/v1/llm-configs - List configs"
echo "    - GET /api/v1/llm-configs/{llmConfigId} - Get config"
echo "    - PUT /api/v1/llm-configs/{llmConfigId} - Update config"
echo "    - DELETE /api/v1/llm-configs/{llmConfigId} - Delete config"
echo "    - GET /api/v1/llm-configs/by-context/{usageContext} - Get by context"
echo "    - GET /api/v1/llm-configs/default/{usageContext} - Get default"
echo ""
echo "  Admin Endpoints:"
echo "    - GET /api/v1/admin/llm-configs - Admin list (React-Admin)"
echo "    - POST /api/v1/admin/llm-configs - Admin create"
echo "    - GET /api/v1/admin/llm-configs/{configId} - Admin get"
echo "    - PUT /api/v1/admin/llm-configs/{configId} - Admin update"
echo "    - DELETE /api/v1/admin/llm-configs/{configId} - Admin delete"
echo ""
echo "  Error Types:"
echo "    - ErrorResponse"
echo ""
echo "Next Steps:"
echo "1. Review generated types: frontend/src/types/api/llm-configs.generated.ts"
echo "2. Update frontend code to import and use these types"
echo "3. Run frontend TypeScript compiler: cd frontend && npm run typecheck"
echo ""
echo "========================================="
