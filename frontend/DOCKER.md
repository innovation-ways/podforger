# PodForger Frontend - Docker Setup

## Overview

The PodForger frontend is a Next.js 16 application containerized for easy deployment and development.

## Prerequisites

- **Docker Desktop** (Windows/Mac) or **Docker Engine** (Linux)
- **Docker Compose** V2 or higher
- Minimum 2GB RAM allocated to Docker

## Quick Start

### Option 1: Using the Launch Script (Recommended)

From the project root:

```bash
./start-frontend.sh
```

The script will:
1. Check if Docker is running
2. Build the frontend image
3. Start the container
4. Verify it's accessible

### Option 2: Manual Docker Compose

```bash
# Build the image
docker-compose build frontend

# Start the container
docker-compose up -d frontend

# View logs
docker-compose logs -f frontend
```

## Architecture

### Multi-Stage Build

The Dockerfile uses a 3-stage build process:

1. **deps**: Installs production dependencies
2. **builder**: Builds the Next.js application
3. **runner**: Creates minimal runtime image

This approach reduces the final image size by ~70% compared to a single-stage build.

### Optimizations

- **Standalone Output**: Next.js standalone mode for minimal runtime
- **Layer Caching**: Optimized COPY order for faster rebuilds
- **Non-Root User**: Runs as `nextjs` user (UID 1001) for security
- **.dockerignore**: Excludes unnecessary files from build context

## Configuration

### Environment Variables

Set in `docker-compose.yml`:

- `NEXT_PUBLIC_API_URL`: Backend API URL (default: http://localhost:8000/api/v1)
- `NODE_ENV`: Node environment (production in container)

### Ports

- **3000**: Frontend web interface (mapped to host)

### Network

The frontend runs in the `podforger-network` bridge network, allowing communication with other PodForger services.

## Development Workflow

### Local Development (Hot Reload)

For development with hot reload, use npm directly instead of Docker:

```bash
cd frontend
npm install
npm run dev
```

### Production Build Testing

To test the production build locally:

```bash
docker-compose up frontend
```

## Container Management

### View Logs

```bash
# Follow logs
docker-compose logs -f frontend

# Last 100 lines
docker-compose logs --tail=100 frontend
```

### Restart Container

```bash
docker-compose restart frontend
```

### Stop Container

```bash
docker-compose stop frontend
```

### Remove Container and Image

```bash
docker-compose down
docker rmi podforger-frontend
```

### Shell Access

```bash
# Bash shell
docker-compose exec frontend sh

# View running processes
docker-compose exec frontend ps aux
```

## Troubleshooting

### Docker Daemon Not Running (WSL2)

**Symptoms**: `Cannot connect to the Docker daemon`

**Solution**:
1. Open Docker Desktop on Windows
2. Wait for Docker to fully start (icon in system tray)
3. Verify: `docker ps`

### Build Failures

**Symptoms**: Build fails during `npm ci` or `npm run build`

**Solutions**:
1. Clear Docker build cache: `docker-compose build --no-cache frontend`
2. Update dependencies: `cd frontend && npm install`
3. Check Node version: Should be 20.x

### Container Starts But Not Accessible

**Symptoms**: Container running but http://localhost:3000 not responding

**Solutions**:
1. Check logs: `docker-compose logs frontend`
2. Verify port binding: `docker-compose ps`
3. Check firewall settings
4. Ensure backend is running if API calls are failing

### Out of Memory

**Symptoms**: Build fails with "JavaScript heap out of memory"

**Solutions**:
1. Increase Docker Desktop memory allocation (Settings > Resources)
2. Recommended: 4GB minimum
3. Restart Docker Desktop

## Performance Considerations

### Build Time

- **First Build**: 5-10 minutes (downloads dependencies, builds Next.js)
- **Subsequent Builds**: 1-2 minutes (uses layer caching)

### Image Size

- **Final Image**: ~200MB (optimized multi-stage build)
- **Build Context**: ~50MB (with .dockerignore)

### Runtime Resources

- **Memory**: 256MB minimum, 512MB recommended
- **CPU**: 0.5 cores minimum, 1 core recommended

## Production Deployment

### Security Hardening

1. **Non-Root User**: Already configured (UID 1001)
2. **Read-Only Filesystem**: Add to docker-compose.yml:
   ```yaml
   read_only: true
   tmpfs:
     - /tmp
     - /app/.next/cache
   ```

3. **Resource Limits**:
   ```yaml
   deploy:
     resources:
       limits:
         cpus: '1'
         memory: 512M
       reservations:
         cpus: '0.5'
         memory: 256M
   ```

### Health Checks

Add to docker-compose.yml:

```yaml
healthcheck:
  test: ["CMD", "node", "-e", "require('http').get('http://localhost:3000/api/health', (r) => process.exit(r.statusCode === 200 ? 0 : 1))"]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 40s
```

### Logging

For production, configure log rotation:

```yaml
logging:
  driver: "json-file"
  options:
    max-size: "10m"
    max-file: "3"
```

## Integration with Backend

The frontend expects the backend API at the URL specified in `NEXT_PUBLIC_API_URL`.

When running both services:

```bash
# Start backend (from backend directory)
docker-compose up -d backend

# Start frontend (from project root)
docker-compose up -d frontend
```

Both services will be in the same network and can communicate.

## Next Steps

- [ ] Add health check endpoint
- [ ] Implement log aggregation
- [ ] Set up monitoring with Prometheus
- [ ] Configure CDN for static assets
- [ ] Add backup/restore procedures
