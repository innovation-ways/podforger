#!/bin/bash
# Rebuild and test TTS service container
# Run after starting Docker Desktop

set -e

echo "========================================"
echo "TTS Service Container Rebuild & Test"
echo "========================================"
echo ""

# Navigate to correct directory
cd "$(dirname "$0")"
echo "Working directory: $(pwd)"
echo ""

# Check Docker is running
echo "1. Checking Docker daemon..."
if ! docker info > /dev/null 2>&1; then
    echo "❌ ERROR: Docker is not running"
    echo "   Please start Docker Desktop on Windows and try again"
    exit 1
fi
echo "✅ Docker is running"
echo ""

# Stop and remove existing containers
echo "2. Stopping existing containers..."
docker-compose down 2>/dev/null || true
echo "✅ Stopped"
echo ""

# Rebuild containers
echo "3. Building TTS service container..."
echo "   (This may take 5-10 minutes)"
if docker-compose build; then
    echo "✅ Build successful"
else
    echo "❌ Build failed"
    exit 1
fi
echo ""

# Start containers
echo "4. Starting TTS service containers..."
if docker-compose up -d; then
    echo "✅ Containers started"
else
    echo "❌ Failed to start containers"
    exit 1
fi
echo ""

# Wait for services to be ready
echo "5. Waiting for services to be ready (60 seconds)..."
sleep 10
for i in {1..5}; do
    echo "   Checking... ($i/5)"
    sleep 10
done
echo ""

# Check container status
echo "6. Container status:"
docker-compose ps
echo ""

# Check logs for errors
echo "7. Checking for startup errors..."
if docker-compose logs tts-service | grep -i "error\|exception\|failed" | head -10; then
    echo "⚠️  Found errors in logs (see above)"
else
    echo "✅ No obvious errors in logs"
fi
echo ""

echo "8. Testing TTS service..."
cd /mnt/c/dev/sandbox/podforger
if python scripts/test_tts_service.py; then
    echo "✅ Tests passed!"
else
    echo "❌ Tests failed"
    exit 1
fi
echo ""

echo "========================================"
echo "✅ TTS Service is ready!"
echo "========================================"
echo ""
echo "Access points:"
echo "  - API: http://localhost:5000"
echo "  - Health: http://localhost:5000/health"
echo ""
echo "Useful commands:"
echo "  - View logs: docker-compose logs -f"
echo "  - Stop: docker-compose down"
echo "  - Restart: docker-compose restart"
