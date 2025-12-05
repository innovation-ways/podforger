#!/bin/bash
# Clean restart script for Next.js frontend
# Ensures no duplicate processes and clears cache

echo "🧹 Cleaning up old processes..."
echo ""

# Use the comprehensive killer script
bash "$(dirname "$0")/kill-all-frontend.sh"

echo ""
echo "🗑️  Clearing Next.js cache..."
cd "$(dirname "$0")" || exit 1
rm -rf .next/cache && echo "   ✅ Cache cleared" || echo "   ℹ️  No cache to clear"

echo ""
echo "🚀 Starting Next.js dev server..."
echo "   → Server will start on http://localhost:3000"
echo "   → Press Ctrl+C to stop"
echo ""

npm run dev
