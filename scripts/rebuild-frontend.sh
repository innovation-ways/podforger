#!/bin/bash
# Rebuild frontend container with all fixes applied

set -e  # Exit on error

echo "========================================="
echo "PodForger Frontend Rebuild Script"
echo "========================================="
echo ""

# Navigate to project root
cd "$(dirname "$0")/.."

echo "Step 1: Checking Docker connectivity..."
if docker pull node:20-alpine >/dev/null 2>&1; then
    echo "✅ Docker connectivity OK"
else
    echo "❌ Docker connectivity issue detected"
    echo ""
    echo "Attempting to fix DNS configuration..."

    # Create Docker daemon config
    sudo mkdir -p /etc/docker
    sudo tee /etc/docker/daemon.json > /dev/null <<EOF
{
  "dns": ["8.8.8.8", "8.8.4.4", "1.1.1.1"],
  "dns-opts": ["ndots:0"],
  "dns-search": ["."]
}
EOF

    echo "DNS configuration updated. Restarting Docker..."
    if command -v systemctl &> /dev/null; then
        sudo systemctl restart docker
    elif command -v service &> /dev/null; then
        sudo service docker restart
    else
        echo "⚠️  Please restart Docker Desktop manually"
        exit 1
    fi

    echo "Waiting for Docker to restart..."
    sleep 5

    # Test again
    if docker pull node:20-alpine >/dev/null 2>&1; then
        echo "✅ Docker connectivity fixed!"
    else
        echo "❌ Still having issues. Please check DOCKER_BUILD_TROUBLESHOOTING.md"
        exit 1
    fi
fi

echo ""
echo "Step 2: Cleaning up old builds..."
docker-compose down frontend 2>/dev/null || true
docker rmi podforger-frontend 2>/dev/null || true

echo ""
echo "Step 3: Building frontend with fixed Dockerfile..."
docker-compose build --no-cache frontend

echo ""
echo "Step 4: Verifying build..."
if docker images | grep -q podforger-frontend; then
    echo "✅ Frontend image built successfully!"
    echo ""
    echo "Image details:"
    docker images podforger-frontend
    echo ""
    echo "To start the frontend:"
    echo "  docker-compose up frontend"
    echo ""
    echo "Or to start all services:"
    echo "  docker-compose up"
else
    echo "❌ Build verification failed"
    exit 1
fi

echo ""
echo "========================================="
echo "Build completed successfully!"
echo "========================================="
