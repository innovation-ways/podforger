/**
 * NextAuth.js Route Handler
 *
 * F070: NextAuth.js Migration
 *
 * This is the main configuration for NextAuth.js authentication.
 * It handles:
 * - Email/password login via FastAPI backend (Credentials provider)
 * - Google OAuth login
 * - JWT session management with httpOnly cookies
 *
 * Security: JWT tokens are stored in httpOnly cookies, eliminating XSS token theft.
 */

import NextAuth, { type NextAuthOptions } from 'next-auth';
import CredentialsProvider from 'next-auth/providers/credentials';
import GoogleProvider from 'next-auth/providers/google';

// Server-side environment variables for backend communication
const BACKEND_AUTH_URL = process.env.NEXT_PUBLIC_AUTH_URL || process.env.AUTH_URL || 'http://localhost:8000';
const BACKEND_API_URL = process.env.NEXT_PUBLIC_API_URL || process.env.API_URL || 'http://localhost:8000/api/v1';

/**
 * NextAuth configuration options
 * Exported for use with getServerSession in server components
 */
export const authOptions: NextAuthOptions = {
  providers: [
    /**
     * Credentials Provider
     * Validates email/password against FastAPI backend
     */
    CredentialsProvider({
      id: 'credentials',
      name: 'Credentials',
      credentials: {
        email: { label: 'Email', type: 'email' },
        password: { label: 'Password', type: 'password' },
      },
      async authorize(credentials) {
        console.log('[Auth] authorize() called with credentials:', JSON.stringify(credentials, null, 2));

        if (!credentials?.email || !credentials?.password) {
          console.log('[Auth] Missing credentials - email:', credentials?.email, 'password:', credentials?.password ? '[REDACTED]' : undefined);
          return null;
        }

        try {
          // Call FastAPI backend to validate credentials
          const loginUrl = `${BACKEND_AUTH_URL}/auth/jwt/login`;
          console.log('[Auth] Calling login URL:', loginUrl);
          console.log('[Auth] Email being sent:', credentials.email);

          let response;
          try {
            response = await fetch(
              loginUrl,
              {
                method: 'POST',
                headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
                body: new URLSearchParams({
                  username: credentials.email,
                  password: credentials.password,
                }),
              }
            );
          } catch (fetchError) {
            console.error('[Auth] Fetch error:', fetchError);
            return null;
          }

          console.log('[Auth] Login response status:', response.status);

          if (!response.ok) {
            // Invalid credentials
            const errorText = await response.text();
            console.log('[Auth] Login failed with status:', response.status, 'body:', errorText);
            return null;
          }

          const authData = await response.json();
          console.log('[Auth] Got access token');

          // Fetch user details using the token
          const userUrl = `${BACKEND_API_URL}/users/me`;
          console.log('[Auth] Fetching user from:', userUrl);

          const userResponse = await fetch(
            userUrl,
            {
              headers: {
                Authorization: `Bearer ${authData.access_token}`,
              },
            }
          );

          console.log('[Auth] User response status:', userResponse.status);

          if (!userResponse.ok) {
            console.log('[Auth] User fetch failed with status:', userResponse.status);
            return null;
          }

          const user = await userResponse.json();
          console.log('[Auth] Got user:', user.email);

          // Return user object for NextAuth session
          // Note: API returns camelCase fields (firstName, lastName, isVerified)
          // IMPORTANT: Include accessToken so it can be used for API calls
          return {
            id: String(user.id),
            email: user.email,
            name: `${user.firstName || ''} ${user.lastName || ''}`.trim() || user.email,
            tier: user.tier || 'free',
            isVerified: user.isVerified ?? false,
            role: user.role || 'user',
            accessToken: authData.access_token,
          };
        } catch (error) {
          console.error('[Auth] Credentials authorize error:', error);
          return null;
        }
      },
    }),

    /**
     * Google OAuth Provider
     * Supports social login with automatic account creation
     */
    ...(process.env.GOOGLE_CLIENT_ID && process.env.GOOGLE_CLIENT_SECRET
      ? [
          GoogleProvider({
            clientId: process.env.GOOGLE_CLIENT_ID,
            clientSecret: process.env.GOOGLE_CLIENT_SECRET,
            authorization: {
              params: {
                prompt: 'consent',
                access_type: 'offline',
                response_type: 'code',
              },
            },
          }),
        ]
      : []),
  ],

  /**
   * Session Configuration
   * Use JWT strategy with 30-day expiration
   */
  session: {
    strategy: 'jwt',
    maxAge: 30 * 24 * 60 * 60, // 30 days
  },

  /**
   * Cookie Configuration
   *
   * Note: Using default NextAuth cookie names for compatibility with withAuth middleware.
   * The default names are:
   * - Development: 'next-auth.session-token'
   * - Production (HTTPS): '__Secure-next-auth.session-token'
   *
   * httpOnly is enabled by default in NextAuth, preventing XSS token theft.
   */

  /**
   * Custom Pages
   * Override default NextAuth pages with custom implementations
   */
  pages: {
    signIn: '/auth/signin',
    signOut: '/auth/signout',
    error: '/auth/error',
  },

  /**
   * Callbacks
   * Customize JWT and session behavior
   */
  callbacks: {
    /**
     * JWT Callback
     * Called whenever a JWT is created or updated
     */
    async jwt({ token, user, account }) {
      // Initial sign-in: add user data to token
      if (user) {
        token.id = user.id;
        token.tier = user.tier;
        token.isVerified = user.isVerified;
        token.role = user.role;
        // Store the FastAPI access token for API calls
        token.accessToken = user.accessToken;
      }
      return token;
    },

    /**
     * Session Callback
     * Called whenever session is checked
     */
    async session({ session, token }) {
      // Add custom fields to session from token
      if (session.user) {
        session.user.id = token.id as string;
        session.user.tier = token.tier as string;
        session.user.isVerified = token.isVerified as boolean;
        session.user.role = token.role as string;
        // Include the FastAPI access token for API calls
        session.accessToken = token.accessToken as string;
      }
      return session;
    },

    /**
     * SignIn Callback
     * Called when a user signs in
     */
    async signIn({ user, account, profile }) {
      // Handle Google OAuth: create/link user in backend
      if (account?.provider === 'google' && profile) {
        try {
          const response = await fetch(
            `${BACKEND_API_URL}/auth/oauth/google`,
            {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                email: profile.email,
                name: profile.name,
                picture: (profile as any).picture || '',
                sub: (profile as any).sub || '',
              }),
            }
          );

          if (!response.ok) {
            console.error('Google OAuth backend sync failed:', await response.text());
            return false;
          }

          const backendUser = await response.json();
          // Update user object with backend data
          user.id = String(backendUser.id);
          user.tier = backendUser.tier || 'free';
          user.isVerified = backendUser.is_verified ?? true;
          user.role = backendUser.role || 'user';
        } catch (error) {
          console.error('Google OAuth backend sync error:', error);
          return false;
        }
      }
      return true;
    },
  },

  /**
   * Events
   * Log authentication events for debugging/auditing
   */
  events: {
    async signIn({ user, account }) {
      console.log(`[Auth] User ${user.email} signed in via ${account?.provider}`);
    },
    async signOut({ token }) {
      console.log(`[Auth] User signed out`);
    },
  },

  /**
   * Debug Mode
   * Enable in development for detailed logging
   */
  debug: process.env.NODE_ENV === 'development',
};

const handler = NextAuth(authOptions);
export { handler as GET, handler as POST };
