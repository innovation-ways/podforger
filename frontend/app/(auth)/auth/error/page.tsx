/**
 * Authentication Error Page
 *
 * F070: NextAuth.js Migration
 *
 * Displays user-friendly error messages for authentication failures.
 */

'use client';

import { Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import Link from 'next/link';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { AlertCircle, ArrowLeft, Loader2 } from 'lucide-react';

/**
 * Error Content Component
 *
 * Displays the error message based on URL parameters
 */
function ErrorContent() {
  const searchParams = useSearchParams();
  const error = searchParams.get('error');

  // Map error codes to user-friendly messages
  const getErrorInfo = (errorCode: string | null) => {
    switch (errorCode) {
      case 'Configuration':
        return {
          title: 'Server Configuration Error',
          description:
            'There is a problem with the server configuration. Please contact support.',
        };
      case 'AccessDenied':
        return {
          title: 'Access Denied',
          description:
            'You do not have permission to access this resource. Please contact support if you believe this is an error.',
        };
      case 'Verification':
        return {
          title: 'Verification Error',
          description:
            'The verification link may have expired or already been used. Please request a new verification email.',
        };
      case 'OAuthSignin':
        return {
          title: 'OAuth Sign-In Error',
          description:
            'There was a problem initiating the sign-in with your social account. Please try again.',
        };
      case 'OAuthCallback':
        return {
          title: 'OAuth Callback Error',
          description:
            'There was a problem completing the sign-in with your social account. Please try again.',
        };
      case 'OAuthCreateAccount':
        return {
          title: 'Account Creation Failed',
          description:
            'Could not create an account using your social profile. Please try a different sign-in method.',
        };
      case 'EmailCreateAccount':
        return {
          title: 'Email Account Error',
          description:
            'Could not create an account with this email address. It may already be in use.',
        };
      case 'Callback':
        return {
          title: 'Callback Error',
          description:
            'There was an error during the authentication callback. Please try signing in again.',
        };
      case 'OAuthAccountNotLinked':
        return {
          title: 'Account Not Linked',
          description:
            'This email address is already associated with a different sign-in method. Please use your original sign-in method.',
        };
      case 'EmailSignin':
        return {
          title: 'Email Sign-In Error',
          description:
            'There was a problem sending the sign-in email. Please try again.',
        };
      case 'CredentialsSignin':
        return {
          title: 'Sign-In Failed',
          description:
            'Invalid email or password. Please check your credentials and try again.',
        };
      case 'SessionRequired':
        return {
          title: 'Session Required',
          description:
            'Please sign in to access this page.',
        };
      default:
        return {
          title: 'Authentication Error',
          description:
            'An unexpected error occurred during authentication. Please try again.',
        };
    }
  };

  const errorInfo = getErrorInfo(error);

  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="space-y-1 text-center">
          <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-destructive/10">
            <AlertCircle className="h-6 w-6 text-destructive" />
          </div>
          <CardTitle className="text-2xl font-bold">{errorInfo.title}</CardTitle>
          <CardDescription className="text-base">
            {errorInfo.description}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <Button asChild className="w-full">
            <Link href="/auth/signin">
              <ArrowLeft className="mr-2 h-4 w-4" />
              Back to Sign In
            </Link>
          </Button>
          <Button variant="outline" asChild className="w-full">
            <Link href="/">Go to Home</Link>
          </Button>
          {error && (
            <p className="text-center text-xs text-muted-foreground">
              Error code: {error}
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

/**
 * Error Page
 *
 * Wrapped in Suspense for useSearchParams
 */
export default function AuthErrorPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      }
    >
      <ErrorContent />
    </Suspense>
  );
}
