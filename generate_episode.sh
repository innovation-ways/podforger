#!/bin/bash
# Simple script to trigger episode generation via API

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

API_URL="http://localhost:8000"

echo -e "${YELLOW}Triggering episode generation via API...${NC}"

# Trigger episode generation via API
response=$(curl -s -w "\n%{http_code}" -X POST "$API_URL/api/v1/episodes/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "podcast_id": 1,
    "date": "2025-10-30"
  }')

# Split response and status code
http_code=$(echo "$response" | tail -n1)
body=$(echo "$response" | sed '$d')

if [ "$http_code" -eq 200 ] || [ "$http_code" -eq 201 ] || [ "$http_code" -eq 202 ]; then
    echo -e "${GREEN}✓ Episode generation started successfully${NC}"
    echo "$body" | python3 -m json.tool 2>/dev/null || echo "$body"
else
    echo -e "${RED}✗ Failed to generate episode (HTTP $http_code)${NC}"
    echo "$body"
    exit 1
fi
