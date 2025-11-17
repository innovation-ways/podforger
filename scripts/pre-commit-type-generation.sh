#!/bin/bash
# pre-commit-type-generation.sh
#
# Git Pre-Commit Hook for Type Generation
# Automatically regenerates TypeScript and Pydantic types from OpenAPI contracts
# before every commit, ensuring types always match contracts.
#
# Installation:
#   cp scripts/pre-commit-type-generation.sh .git/hooks/pre-commit
#   chmod +x .git/hooks/pre-commit
#
# Or via symbolic link:
#   ln -sf ../../scripts/pre-commit-type-generation.sh .git/hooks/pre-commit

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo ""
echo "🔄 Pre-commit: Checking OpenAPI contracts and types..."

# Check if any OpenAPI contracts changed
CONTRACTS_CHANGED=$(git diff --cached --name-only | grep -E 'api-contracts/.*\.(yaml|yml)$' || true)

if [ -z "$CONTRACTS_CHANGED" ]; then
    echo -e "${GREEN}✓${NC} No contract changes detected, skipping type generation"
    echo ""
    exit 0
fi

echo ""
echo -e "${YELLOW}→${NC} OpenAPI contracts changed:"
echo "$CONTRACTS_CHANGED" | sed 's/^/  /'
echo ""

# Regenerate types
echo "🔧 Regenerating types from contracts..."
if ./scripts/validate-and-generate-types.sh > /tmp/type-gen.log 2>&1; then
    echo -e "${GREEN}✓${NC} Types regenerated successfully"

    # Stage generated files
    git add frontend/src/types/api.generated.ts 2>/dev/null || true
    git add backend/app/schemas/api.generated.py 2>/dev/null || true
    git add docs/reports/contract-validation-report.md 2>/dev/null || true

    echo -e "${GREEN}✓${NC} Generated types staged for commit"
    echo ""
    exit 0
else
    echo -e "${RED}✗${NC} Type generation failed!"
    echo ""
    echo "Error log:"
    cat /tmp/type-gen.log
    echo ""
    echo -e "${RED}Commit aborted.${NC} Fix contract errors before committing."
    echo ""
    exit 1
fi
