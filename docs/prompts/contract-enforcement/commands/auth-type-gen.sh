#!/bin/bash
# Type Generation Command for Authentication API
# Contract: api-contracts/v1/auth-api.yaml
# Generated Types: frontend/src/types/api/auth.generated.ts

set -e  # Exit on error

echo "========================================="
echo "  Authentication API - Type Generation"
echo "========================================="
echo ""

# Step 1: Validate OpenAPI Contract
echo "Step 1: Validating OpenAPI contract..."
npx @apidevtools/swagger-cli validate api-contracts/v1/auth-api.yaml
if [ $? -eq 0 ]; then
    echo "✅ Contract validation passed"
else
    echo "❌ Contract validation failed"
    exit 1
fi
echo ""

# Step 2: Generate TypeScript Types
echo "Step 2: Generating TypeScript types..."
npx openapi-typescript api-contracts/v1/auth-api.yaml \
  --output frontend/src/types/api/auth.generated.ts \
  --alphabetize \
  --empty-objects-unknown

if [ $? -eq 0 ]; then
    echo "✅ TypeScript types generated: frontend/src/types/api/auth.generated.ts"
else
    echo "❌ TypeScript type generation failed"
    exit 1
fi
echo ""

# Step 3: Generate Pydantic Models (Optional - if auto-generation desired)
# NOTE: We manually update Pydantic models with aliases, so this is commented out
# echo "Step 3: Generating Pydantic models..."
# datamodel-codegen \
#   --input api-contracts/v1/auth-api.yaml \
#   --input-file-type openapi \
#   --output backend/app/schemas/generated/auth.py \
#   --output-model-type pydantic_v2.BaseModel

# Step 4: Verify Generated Files
echo "Step 3: Verifying generated files..."
if [ -f "frontend/src/types/api/auth.generated.ts" ]; then
    echo "✅ Generated TypeScript types exist"
    echo ""
    echo "Preview (first 30 lines):"
    echo "---"
    head -n 30 frontend/src/types/api/auth.generated.ts
    echo "..."
    echo "---"
else
    echo "❌ Generated TypeScript types not found"
    exit 1
fi
echo ""

# Step 5: Display Summary
echo "========================================="
echo "  Summary"
echo "========================================="
echo "✅ Contract validated: auth-api.yaml"
echo "✅ TypeScript types generated"
echo ""
echo "Generated Types:"
echo "  - UserRegisterRequest"
echo "  - LoginRequest"
echo "  - LoginResponse"
echo "  - UserResponse"
echo "  - UserPreferences"
echo "  - ForgotPasswordRequest"
echo "  - ResetPasswordRequest"
echo "  - VerifyEmailRequest"
echo "  - ErrorResponse"
echo ""
echo "Next Steps:"
echo "1. Review generated types: frontend/src/types/api/auth.generated.ts"
echo "2. Update frontend code to import and use these types"
echo "3. Run frontend TypeScript compiler: cd frontend && npm run typecheck"
echo ""
echo "========================================="
