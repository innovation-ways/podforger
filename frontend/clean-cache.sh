#!/usr/bin/env bash
# Clean Next.js/Turbopack cache directories
# Run this if you encounter permission errors with npm run dev

set -e

echo "🧹 Cleaning Next.js cache directories..."

# Remove cache directories
rm -rf .next .turbo node_modules/.cache 2>/dev/null || true

echo "✅ Cache cleaned successfully!"
echo ""
echo "You can now run: npm run dev"
