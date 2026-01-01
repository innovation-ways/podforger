/**
 * NextAuth.js Route Handler
 *
 * F070: NextAuth.js Migration
 * Updated: 2024-12-13 - Added isActive to session user object
 *
 * This is the route handler for NextAuth.js authentication.
 * Configuration is shared via @/lib/auth-config.ts to avoid
 * TypeScript issues with dynamic route folder imports.
 *
 * Security: JWT tokens are stored in httpOnly cookies, eliminating XSS token theft.
 */

import NextAuth from 'next-auth';
import { authOptions } from '@/lib/auth-config';

// Re-export authOptions for backward compatibility with any existing imports
export { authOptions };

const handler = NextAuth(authOptions);
export { handler as GET, handler as POST };
