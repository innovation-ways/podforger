import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Enable standalone output for production builds (required for Docker)
  output: process.env.NODE_ENV === 'production' ? 'standalone' : undefined,

  // Proxy rewrites for API routes that bypass Next.js API routes
  // Used for audio streaming to avoid CORS issues with audio elements
  async rewrites() {
    const backendUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
    return [
      {
        // Proxy voice sample requests to backend
        source: '/api/casters/:id/voice-sample',
        destination: `${backendUrl}/podcasts/casters/references/:id/voice-sample`,
      },
    ];
  },

  images: {
    remotePatterns: [
      {
        protocol: 'https',
        hostname: 'placehold.co',
      },
      {
        protocol: 'http',
        hostname: 'localhost',
        port: '8000',
        pathname: '/users/me/avatar',
      },
      {
        protocol: 'http',
        hostname: 'localhost',
        port: '8000',
        pathname: '/api/v1/podcasts/**',
      },
      {
        // Landing page cover images use /api/podcasts/:id/cover path
        protocol: 'http',
        hostname: 'localhost',
        port: '8000',
        pathname: '/api/podcasts/**',
      },
    ],
    dangerouslyAllowSVG: true,
    contentDispositionType: 'attachment',
    contentSecurityPolicy: "default-src 'self'; script-src 'none'; sandbox;",
  },
};

export default nextConfig;
