# PodForger Frontend Dockerfile
# Multi-stage build for Next.js 16 application

# Stage 1: Dependencies
FROM node:22.22.0-alpine AS deps
WORKDIR /app

# Install dependencies based on package manager
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts

# Stage 2: Builder
FROM node:22.22.0-alpine AS builder
WORKDIR /app

# Accept build arguments for Next.js public environment variables
# These must be set at build time as Next.js embeds them in the static bundle
# Production: Set via Dokploy build args or environment
ARG NEXT_PUBLIC_API_URL
ARG NEXT_PUBLIC_AUTH_URL

# Copy dependencies from deps stage
COPY --from=deps /app/node_modules ./node_modules
COPY . .

# Build Next.js application with standalone output
# Set NEXT_PUBLIC_* vars as ENV so Next.js can embed them during build
ENV NEXT_TELEMETRY_DISABLED=1
ENV NODE_ENV=production
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL}
ENV NEXT_PUBLIC_AUTH_URL=${NEXT_PUBLIC_AUTH_URL}
RUN npm run build

# Stage 3: Runner
FROM node:22.22.0-alpine AS runner
WORKDIR /app

ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1

# Create non-root user
RUN addgroup --system --gid 1001 nodejs && \
    adduser --system --uid 1001 nextjs

# Copy necessary files from builder
COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs

EXPOSE 3000

ENV PORT=3000
ENV HOSTNAME="0.0.0.0"

CMD ["node", "server.js"]
