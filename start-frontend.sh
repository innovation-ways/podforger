#!/bin/bash
# PodForger Frontend Docker Launch Script

set -e

echo "🚀 PodForger Frontend Docker Launch"
echo "===================================="
echo ""

# Check if Docker daemon is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker daemon is not running!"
    echo ""
    echo "📋 Please start Docker Desktop on Windows:"
    echo "   1. Open Docker Desktop from the Start menu"
    echo "   2. Wait for Docker to start (icon in system tray)"
    echo "   3. Run this script again"
    echo ""
    exit 1
fi

echo "✅ Docker daemon is running"
echo ""

# Build the frontend image
echo "🔨 Building frontend Docker image..."
echo "This may take a few minutes on first run..."
docker-compose build frontend

echo ""
echo "✅ Build complete!"
echo ""

# Start the container
echo "🚢 Starting frontend container..."
docker-compose up -d frontend

echo ""
echo "✅ Container started!"
echo ""

# Wait for container to be ready
echo "⏳ Waiting for frontend to be ready..."
sleep 5

# Check if container is running
if docker-compose ps | grep -q "podforger-frontend.*Up"; then
    echo "✅ Frontend is running!"
    echo ""
    echo "🌐 Frontend is accessible at: http://localhost:3000"
    echo ""
    echo "📋 Useful commands:"
    echo "   View logs:        docker-compose logs -f frontend"
    echo "   Stop container:   docker-compose stop frontend"
    echo "   Restart:          docker-compose restart frontend"
    echo "   Remove:           docker-compose down"
    echo ""
else
    echo "❌ Container failed to start. Checking logs..."
    docker-compose logs frontend
    exit 1
fi
