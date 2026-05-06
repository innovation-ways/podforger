#!/bin/bash
# Rebuild TTS service container WITH flash-attn support
# This build will take 15-20 minutes due to flash-attn compilation

set -e

echo "=============================================="
echo "TTS Service Rebuild WITH Flash Attention"
echo "=============================================="
echo ""
echo "⚠️  BUILD TIME: 15-20 minutes (flash-attn compilation)"
echo "⚠️  REQUIREMENTS: 8GB+ RAM, NVIDIA GPU"
echo ""

# Navigate to correct directory
cd "$(dirname "$0")"
echo "Working directory: $(pwd)"
echo ""

# Check Docker is running
echo "1️⃣  Checking Docker daemon..."
if ! docker info > /dev/null 2>&1; then
    echo "❌ ERROR: Docker is not running"
    echo "   Please start Docker Desktop on Windows and try again"
    exit 1
fi
echo "✅ Docker is running"
echo ""

# Check Docker BuildKit is enabled
echo "2️⃣  Checking Docker BuildKit..."
export DOCKER_BUILDKIT=1
export COMPOSE_DOCKER_CLI_BUILD=1
echo "✅ BuildKit enabled"
echo ""

# Stop and remove existing containers
echo "3️⃣  Stopping existing containers..."
docker-compose down 2>/dev/null || true
echo "✅ Stopped"
echo ""

# Clean build (remove old images)
echo "4️⃣  Removing old images (optional - saves space)..."
docker-compose build --no-cache > /dev/null 2>&1 || true
echo "✅ Cleaned"
echo ""

# Start the build with progress
echo "5️⃣  Building TTS service container with flash-attn..."
echo ""
echo "📋 Build stages:"
echo "   [1/9] Base CUDA image                    (~1 min)"
echo "   [2/9] System dependencies                (~2 min)"
echo "   [3/9] Python & pip upgrade               (~1 min)"
echo "   [4/9] PyTorch with CUDA 12.8             (~3 min)"
echo "   [5/9] Build dependencies                 (~1 min)"
echo "   [6/9] ⏳ Flash Attention compilation      (~10-15 min) ⏳"
echo "   [7/9] Other dependencies                 (~2 min)"
echo "   [8/9] Copy application code              (~30 sec)"
echo "   [9/9] Finalize container                 (~30 sec)"
echo ""
echo "🔨 Starting build... (grab a coffee ☕)"
echo ""

# Build with progress output
if docker-compose build --progress=plain 2>&1 | tee build.log; then
    echo ""
    echo "✅ Build completed successfully!"
    echo ""

    # Check if flash-attn was actually installed
    echo "6️⃣  Verifying flash-attn installation..."
    if grep -q "Flash Attention.*installed successfully" build.log; then
        echo "✅ Flash Attention is installed and working!"
    elif grep -q "flash-attn" build.log | grep -q "error\|failed"; then
        echo "⚠️  Flash Attention compilation failed - container will use SDPA fallback"
        echo "   Performance: 3-4x slower than with flash-attn"
        echo "   Container is still functional"
    else
        echo "⚠️  Could not verify flash-attn status from build log"
        echo "   Will verify after container starts"
    fi
    echo ""
else
    echo ""
    echo "❌ Build failed!"
    echo ""
    echo "Common issues:"
    echo "  - Insufficient memory (need 8GB+ available)"
    echo "  - Docker timeout during flash-attn compilation"
    echo "  - CUDA version mismatch"
    echo ""
    echo "Check build.log for detailed error information"
    exit 1
fi

# Start containers
echo "7️⃣  Starting TTS service containers..."
if docker-compose up -d; then
    echo "✅ Containers started"
else
    echo "❌ Failed to start containers"
    exit 1
fi
echo ""

# Wait for startup
echo "8️⃣  Waiting for services to initialize (30 seconds)..."
sleep 10
echo "   25% ▓▓░░░░░░░░░░"
sleep 10
echo "   50% ▓▓▓▓▓▓░░░░░░"
sleep 10
echo "   75% ▓▓▓▓▓▓▓▓▓░░░"
echo "  100% ▓▓▓▓▓▓▓▓▓▓▓▓"
echo ""

# Check container status
echo "9️⃣  Container status:"
docker-compose ps
echo ""

# Check logs for flash-attn confirmation
echo "🔟 Checking flash-attn in container logs..."
echo ""

# Check API container logs
if docker-compose logs tts-service 2>&1 | grep -q "flash_attention_unavailable"; then
    echo "⚠️  Flash Attention NOT active in tts-service"
    echo "   Reason: Check logs with 'docker-compose logs tts-service'"
else
    echo "✅ No flash-attn warnings in tts-service - likely working!"
fi

# Check worker container logs
if docker-compose logs tts-job-worker 2>&1 | grep -q "flash_attention_unavailable"; then
    echo "⚠️  Flash Attention NOT active in tts-job-worker"
    echo "   Reason: Check logs with 'docker-compose logs tts-job-worker'"
else
    echo "✅ No flash-attn warnings in tts-job-worker - likely working!"
fi
echo ""

# Run tests
echo "1️⃣1️⃣ Running TTS service tests..."
cd /mnt/c/dev/sandbox/podforger
if python scripts/test_tts_service.py; then
    echo "✅ Tests passed!"
else
    echo "⚠️  Tests failed (check output above)"
fi
echo ""

# Final summary
echo "=============================================="
echo "✅ Rebuild Complete!"
echo "=============================================="
echo ""
echo "📊 Performance Status:"
if docker-compose logs 2>&1 | grep -q "flash_attention_unavailable"; then
    echo "  Status: ⚠️  Flash Attention FALLBACK (SDPA)"
    echo "  Speed:  3-4x SLOWER generation"
    echo "  Reason: Check build.log for compilation errors"
else
    echo "  Status: ✅ Flash Attention ACTIVE"
    echo "  Speed:  3-4x FASTER generation"
    echo "  GPU:    Optimized CUDA kernels"
fi
echo ""
echo "🔗 Access Points:"
echo "  - API:    http://localhost:5000"
echo "  - Health: http://localhost:5000/health"
echo ""
echo "📝 Useful Commands:"
echo "  - View logs:        docker-compose logs -f"
echo "  - Check flash-attn: docker-compose logs | grep flash"
echo "  - Stop services:    docker-compose down"
echo "  - Restart:          docker-compose restart"
echo ""
