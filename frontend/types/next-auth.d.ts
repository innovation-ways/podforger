/**
 * NextAuth.js TypeScript Type Declarations
 *
 * F071: NextAuth Authentication Cleanup
 *
 * Extends NextAuth.js default types with PodForger-specific user properties.
 * These types are used throughout the application for type-safe session access.
 */

import { DefaultSession, DefaultUser } from 'next-auth';
import { JWT as DefaultJWT } from 'next-auth/jwt';

declare module 'next-auth' {
  /**
   * Extended Session type with PodForger user properties
   */
  interface Session {
    user: {
      /** Database user ID */
      id: string;
      /** User's first name */
      firstName?: string | null;
      /** User's last name */
      lastName?: string | null;
      /** User's subscription tier (free, basic, pro, enterprise) */
      tier: string;
      /** Whether user's email is verified */
      isVerified: boolean;
      /** Whether user account is active */
      isActive?: boolean;
      /** Whether user is a superuser */
      isSuperuser: boolean;
      /** User role (user, admin, superadmin) */
      role: string;
    } & DefaultSession['user'];
    /** F071 FIX: FastAPI JWT access token for backend API authentication */
    accessToken?: string;
  }

  /**
   * Extended User type returned from authorize callback
   */
  interface User extends DefaultUser {
    /** User's first name */
    firstName?: string | null;
    /** User's last name */
    lastName?: string | null;
    /** User's subscription tier */
    tier: string;
    /** Whether user's email is verified */
    isVerified: boolean;
    /** Whether user account is active */
    isActive?: boolean;
    /** Whether user is a superuser */
    isSuperuser: boolean;
    /** User role */
    role: string;
    /** F071 FIX: FastAPI JWT access token for backend API authentication */
    accessToken?: string;
  }
}

declare module 'next-auth/jwt' {
  /**
   * Extended JWT type with PodForger user properties
   */
  interface JWT extends DefaultJWT {
    /** Database user ID */
    id: string;
    /** User's first name */
    firstName?: string | null;
    /** User's last name */
    lastName?: string | null;
    /** User's subscription tier */
    tier: string;
    /** Whether user's email is verified */
    isVerified: boolean;
    /** Whether user account is active */
    isActive?: boolean;
    /** Whether user is a superuser */
    isSuperuser: boolean;
    /** User role */
    role: string;
    /** F071 FIX: FastAPI JWT access token for backend API authentication */
    accessToken?: string;
  }
}
