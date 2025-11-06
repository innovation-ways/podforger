import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Enable standalone output only for production builds
  ...(process.env.NODE_ENV === 'production' && { output: 'standalone' }),

  images: {
    remotePatterns: [
      {
        protocol: 'https',
        hostname: 'placehold.co',
      },
    ],
    dangerouslyAllowSVG: true,
    contentDispositionType: 'attachment',
    contentSecurityPolicy: "default-src 'self'; script-src 'none'; sandbox;",
  },
};

export default nextConfig;
