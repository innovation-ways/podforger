#!/bin/bash
# Type Generation Command for Users API
# Contract: api-contracts/v1/users-api.yaml
# Generated Types: frontend/src/types/api/users.generated.ts

set -e  # Exit on error

echo "========================================="
echo "  Users API - Type Generation"
echo "========================================="
echo ""

# Step 1: Validate OpenAPI Contract
echo "Step 1: Validating OpenAPI contract..."
npx @apidevtools/swagger-cli validate api-contracts/v1/users-api.yaml
if [ $? -eq 0 ]; then
    echo "✅ Contract validation passed"
else
    echo "❌ Contract validation failed"
    exit 1
fi
echo ""

# Step 2: Generate TypeScript Types
echo "Step 2: Generating TypeScript types..."
npx openapi-typescript api-contracts/v1/users-api.yaml \
  --output frontend/src/types/api/users.generated.ts \
  --alphabetize \
  --empty-objects-unknown

if [ $? -eq 0 ]; then
    echo "✅ TypeScript types generated: frontend/src/types/api/users.generated.ts"
else
    echo "❌ TypeScript type generation failed"
    exit 1
fi
echo ""

# Step 3: Verify Generated Files
echo "Step 3: Verifying generated files..."
if [ -f "frontend/src/types/api/users.generated.ts" ]; then
    echo "✅ Generated TypeScript types exist"
    echo ""
    echo "Preview (first 40 lines):"
    echo "---"
    head -n 40 frontend/src/types/api/users.generated.ts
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
echo "✅ Contract validated: users-api.yaml"
echo "✅ TypeScript types generated"
echo ""
echo "Generated Types:"
echo "  User Profile Types:"
echo "    - UserProfile"
echo "    - UserProfileUpdate"
echo "    - UserActivityStats"
echo ""
echo "  User Preferences Types:"
echo "    - UserPreferences"
echo "    - UserPreferencesUpdate"
echo "    - UserPreferencesReplace"
echo ""
echo "  Avatar Types:"
echo "    - AvatarUploadResponse"
echo "    - AvatarInfoResponse"
echo ""
echo "  Admin User Types:"
echo "    - AdminUserSummary"
echo "    - AdminUserCreate"
echo "    - AdminUserUpdate"
echo ""
echo "  Error Types:"
echo "    - ErrorResponse"
echo ""
echo "Next Steps:"
echo "1. Review generated types: frontend/src/types/api/users.generated.ts"
echo "2. Update frontend code to import and use these types"
echo "3. Run frontend TypeScript compiler: cd frontend && npm run typecheck"
echo ""
echo "========================================="
