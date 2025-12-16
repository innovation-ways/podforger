/**
 * NextAuth.js Route Handler
 *
 * F070: NextAuth.js Migration
 * Updated: 2024-12-13 - Added isActive to session user object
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
        if (!credentials?.email || !credentials?.password) {
          return null;
        }

        try {
          // Call FastAPI backend to validate credentials
          const loginUrl = `${BACKEND_AUTH_URL}/auth/jwt/login`;

          const response = await fetch(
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

          if (!response.ok) {
            return null;
          }

          const authData = await response.json();

          // F071 FIX: Backend now returns user data + access_token
          // Store access_token in user object so it can be added to JWT
          return {
            id: String(authData.id),
            email: authData.email,
            name: authData.email,
            tier: 'free',
            isVerified: authData.is_verified ?? false,
            role: authData.role || 'user',
            isSuperuser: authData.is_superuser ?? false,
            accessToken: authData.access_token, // Store for API authentication
          };
        } catch (error) {
          console.error('Authentication error:', error);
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
        token.isSuperuser = user.isSuperuser;
        // F071 FIX: Store accessToken for backend API authentication
        token.accessToken = user.accessToken;
        // Store firstName and lastName for sidebar display
        token.firstName = user.firstName;
        token.lastName = user.lastName;
      }

      return token;
    },

    /**
     * Session Callback
     * Called whenever session is checked
     *
     * IMPORTANT: Fetches fresh user data from backend to ensure
     * session reflects latest state (e.g., email verification status)
     */
    async session({ session, token }) {
      // Fetch fresh user data from backend to ensure session is up-to-date
      // This is especially important for is_verified status which can change
      // after login (e.g., when user clicks email verification link)
      try {
        const response = await fetch(`${BACKEND_AUTH_URL}/auth/session`, {
          headers: {
            'Authorization': `Bearer ${token.accessToken}`,
            'Content-Type': 'application/json',
          },
        });

        if (response.ok) {
          const backendUser = await response.json();
          // Use fresh data from backend
          session.user = {
            id: String(backendUser.user_id),
            name: backendUser.name,
            email: backendUser.email,
            firstName: backendUser.first_name, // ← Fresh from database
            lastName: backendUser.last_name, // ← Fresh from database
            tier: backendUser.tier,
            isVerified: backendUser.is_verified, // ← Fresh from database
            isActive: backendUser.is_active, // ← Fresh from database
            role: backendUser.role,
            isSuperuser: backendUser.role === 'admin',
          };
        } else {
          // Fallback to token data if backend call fails
          session.user = {
            id: token.id as string,
            name: token.name as string,
            email: token.email as string,
            firstName: token.firstName as string | null,
            lastName: token.lastName as string | null,
            tier: token.tier as string,
            isVerified: token.isVerified as boolean,
            isActive: true, // Default to active if backend unavailable
            role: token.role as string,
            isSuperuser: token.isSuperuser as boolean,
          };
        }
      } catch (error) {
        console.error('Failed to fetch fresh session data from backend:', error);
        // Fallback to token data on error
        session.user = {
          id: token.id as string,
          name: token.name as string,
          email: token.email as string,
          firstName: token.firstName as string | null,
          lastName: token.lastName as string | null,
          tier: token.tier as string,
          isVerified: token.isVerified as boolean,
          isActive: true, // Default to active if backend unavailable
          role: token.role as string,
          isSuperuser: token.isSuperuser as boolean,
        };
      }

      // F071 FIX: Include accessToken for backend API authentication
      session.accessToken = token.accessToken as string;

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
          // F071 FIX: Store accessToken for backend API authentication
          user.accessToken = backendUser.access_token;
          user.isSuperuser = backendUser.is_superuser ?? false;
        } catch (error) {
          console.error('Google OAuth backend sync error:', error);
          return false;
        }
      }
      return true;
    },
  },

  /**
   * Debug Mode
   * Disabled for production - enable only when troubleshooting auth issues
   */
  debug: false,
};

const handler = NextAuth(authOptions);
export { handler as GET, handler as POST };
