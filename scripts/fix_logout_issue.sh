#!/bin/bash
#
# Fix Logout Button Issue - Clear Cached State
#
# This script resolves the "UserPreference not found" error by:
# 1. Clearing Python bytecode cache
# 2. Rebuilding Docker containers
# 3. Resetting the database schema
#

set -e  # Exit on error

echo "================================================"
echo "   PodForger: Fix Logout Button Issue"
echo "================================================"
echo ""

echo "Step 1/5: Cleaning Python bytecode cache..."
find backend -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find backend -name "*.pyc" -delete 2>/dev/null || true
echo "✓ Python cache cleared"
echo ""

echo "Step 2/5: Stopping Docker containers..."
docker-compose down
echo "✓ Containers stopped"
echo ""

echo "Step 3/5: Removing Docker volumes (database will be reset)..."
read -p "This will delete all data. Continue? (y/N) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    docker-compose down -v
    echo "✓ Volumes removed"
else
    echo "⚠ Skipping volume removal"
fi
echo ""

echo "Step 4/5: Rebuilding Docker containers..."
docker-compose build --no-cache backend
echo "✓ Containers rebuilt"
echo ""

echo "Step 5/5: Starting services..."
docker-compose up -d
echo "✓ Services started"
echo ""

echo "================================================"
echo "   Waiting for services to be ready..."
echo "================================================"
sleep 10

echo ""
echo "✓ Fix complete!"
echo ""
echo "Next steps:"
echo "1. Access the application at http://localhost:3000"
echo "2. Try logging in and then logging out"
echo "3. The logout button should now work correctly"
echo ""
echo "If issues persist, check logs with:"
echo "  docker-compose logs backend"
echo ""
