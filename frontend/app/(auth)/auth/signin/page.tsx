/**
 * Custom Sign-In Page
 *
 * F071: NextAuth Authentication Cleanup
 *
 * Provides email/password and Google OAuth sign-in options.
 * Uses NextAuth.js signIn function for authentication.
 * Implements role-based redirect (admin → /admin, user → /dashboard).
 */

'use client';

import { useState, useEffect, Suspense } from 'react';
import { useSearchParams, useRouter } from 'next/navigation';
import { signIn, getSession, getProviders, type ClientSafeProvider } from 'next-auth/react';
import Link from 'next/link';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Loader2, AlertCircle, CheckCircle } from 'lucide-react';

/**
 * Sign-In Form Component
 *
 * Handles the sign-in form logic and UI
 */
function SignInForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const rawCallbackUrl = searchParams.get('callbackUrl');
  // Prevent redirect loops - if callbackUrl is an auth page, redirect to dashboard instead
  const isAuthPath = rawCallbackUrl?.startsWith('/auth/') || rawCallbackUrl?.startsWith('/login') || rawCallbackUrl?.startsWith('/register');
  const callbackUrl = (rawCallbackUrl && !isAuthPath) ? rawCallbackUrl : '/dashboard';
  const errorParam = searchParams.get('error');
  const verifiedParam = searchParams.get('verified');
  const deletedParam = searchParams.get('deleted');

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isGoogleLoading, setIsGoogleLoading] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [providers, setProviders] = useState<Record<string, ClientSafeProvider> | null>(null);
  const [providersLoading, setProvidersLoading] = useState(true);

  // Fetch available auth providers on mount
  useEffect(() => {
    const fetchProviders = async () => {
      try {
        const res = await getProviders();
        setProviders(res);
      } catch (error) {
        console.error('[SignIn] Failed to fetch providers:', error);
      } finally {
        setProvidersLoading(false);
      }
    };
    fetchProviders();
  }, []);

  // Check if Google provider is available
  const isGoogleAvailable = providers?.google !== undefined;

  // Map NextAuth error codes to user-friendly messages
  const getErrorMessage = (error: string | null) => {
    switch (error) {
      case 'CredentialsSignin':
        return 'Invalid email or password. Please try again.';
      case 'OAuthSignin':
      case 'OAuthCallback':
      case 'OAuthCreateAccount':
        return 'There was a problem with the social login. Please try again.';
      case 'EmailCreateAccount':
        return 'Could not create account with this email.';
      case 'Callback':
        return 'Authentication callback failed. Please try again.';
      case 'OAuthAccountNotLinked':
        return 'This email is already associated with a different sign-in method.';
      case 'SessionRequired':
        return 'Please sign in to access this page.';
      default:
        return error ? 'An error occurred. Please try again.' : null;
    }
  };

  const handleCredentialsSignIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setFormError(null);

    try {
      // F071 FIX: Use redirect: false and manually navigate after session is ready
      const result = await signIn('credentials', {
        email,
        password,
        redirect: false, // Don't use NextAuth redirect - handle it ourselves
      });

      if (result?.error) {
        setFormError(getErrorMessage(result.error) || 'Invalid email or password');
        setIsLoading(false);
      } else if (result?.ok) {
        // Success! Wait for session to be fully established
        console.log('[SignIn] Login successful, waiting for session...');

        // Force session check to ensure cookie is set
        const session = await getSession();
        console.log('[SignIn] Session confirmed:', session?.user?.email);

        // Small delay to ensure cookie is propagated
        await new Promise(resolve => setTimeout(resolve, 500));
        console.log('[SignIn] Performing full page navigation to:', callbackUrl);

        // Use full page navigation to ensure middleware sees the session cookie
        window.location.href = callbackUrl;
      }
    } catch (err) {
      console.error('[SignIn] Error:', err);
      setFormError('An unexpected error occurred. Please try again.');
      setIsLoading(false);
    }
  };

  const handleGoogleSignIn = async () => {
    setIsGoogleLoading(true);
    setFormError(null);
    await signIn('google', { callbackUrl });
  };

  const displayError = formError || getErrorMessage(errorParam);

  return (
    <div className="w-full animate-fade-in-up">
      {/* Header */}
      <div className="text-center mb-8">
        <h1
          className="text-display-sm mb-2"
          style={{ fontFamily: 'var(--font-clash)' }}
        >
          Welcome back
        </h1>
        <p className="text-body-md text-muted-foreground">
          Sign in to continue to your studio
        </p>
      </div>

      {/* Success Alert - Email Verified */}
      {verifiedParam === 'true' && (
        <Alert className="mb-6 border-green-500/50 bg-green-500/10">
          <CheckCircle className="h-4 w-4 text-green-500" />
          <AlertDescription className="text-green-700 dark:text-green-400">
            Your email has been verified! Please sign in to continue.
          </AlertDescription>
        </Alert>
      )}

      {/* Info Alert - Account Deleted (F092) */}
      {deletedParam === 'true' && (
        <Alert className="mb-6 border-blue-500/50 bg-blue-500/10">
          <CheckCircle className="h-4 w-4 text-blue-500" />
          <AlertDescription className="text-blue-700 dark:text-blue-400">
            Your account has been successfully deleted. We&apos;re sorry to see you go.
          </AlertDescription>
        </Alert>
      )}

      {/* Error Alert */}
      {displayError && (
        <Alert variant="destructive" className="mb-6 border-destructive/50 bg-destructive/10">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{displayError}</AlertDescription>
        </Alert>
      )}

      {/* Google Sign In Button - Only show if Google OAuth is configured */}
      {providersLoading ? (
        <div className="w-full h-12 flex items-center justify-center border border-border/60 rounded-md">
          <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
        </div>
      ) : isGoogleAvailable ? (
        <Button
          variant="outline"
          className="w-full h-12 text-base font-medium border-border/60 hover:border-primary/50 hover:bg-primary/5 transition-all duration-300"
          onClick={handleGoogleSignIn}
          disabled={isGoogleLoading || isLoading}
        >
          {isGoogleLoading ? (
            <Loader2 className="mr-3 h-5 w-5 animate-spin" />
          ) : (
            <svg className="mr-3 h-5 w-5" viewBox="0 0 24 24">
              <path
                d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                fill="#4285F4"
              />
              <path
                d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                fill="#34A853"
              />
              <path
                d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
                fill="#FBBC05"
              />
              <path
                d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
                fill="#EA4335"
              />
            </svg>
          )}
          Continue with Google
        </Button>
      ) : null}

      {/* Divider - Adjust text based on Google availability */}
      <div className="relative my-6">
        <div className="absolute inset-0 flex items-center">
          <div className="w-full border-t border-border/60" />
        </div>
        <div className="relative flex justify-center">
          <span className="bg-card px-4 text-sm text-muted-foreground">
            {isGoogleAvailable ? 'or continue with email' : 'Sign in with email'}
          </span>
        </div>
      </div>

      {/* Email/Password Form */}
      <form onSubmit={handleCredentialsSignIn} className="space-y-5">
        <div className="space-y-2">
          <Label htmlFor="email" className="text-sm font-medium">
            Email address
          </Label>
          <Input
            id="email"
            type="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            disabled={isLoading}
            autoComplete="email"
            className="h-12 px-4 border-border/60 focus:border-primary/50 focus:ring-primary/20 transition-all duration-300"
          />
        </div>

        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <Label htmlFor="password" className="text-sm font-medium">
              Password
            </Label>
            <Link
              href="/auth/reset-password"
              className="text-sm text-muted-foreground hover:text-primary transition-colors duration-200"
            >
              Forgot password?
            </Link>
          </div>
          <Input
            id="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            disabled={isLoading}
            autoComplete="current-password"
            className="h-12 px-4 border-border/60 focus:border-primary/50 focus:ring-primary/20 transition-all duration-300"
          />
        </div>

        <Button
          type="submit"
          className="w-full h-12 text-base font-semibold bg-primary hover:bg-primary/90 transition-all duration-300 hover:shadow-lg hover:shadow-primary/25"
          disabled={isLoading || isGoogleLoading}
        >
          {isLoading ? (
            <>
              <Loader2 className="mr-2 h-5 w-5 animate-spin" />
              Signing in...
            </>
          ) : (
            'Sign in'
          )}
        </Button>
      </form>

      {/* Sign Up Link */}
      <p className="mt-8 text-center text-sm text-muted-foreground">
        New to PodForger?{' '}
        <Link
          href="/register"
          className="font-semibold text-primary hover:text-primary/80 transition-colors duration-200"
        >
          Create an account
        </Link>
      </p>
    </div>
  );
}

/**
 * Sign-In Page
 *
 * Wrapped in Suspense for useSearchParams
 */
export default function SignInPage() {
  return (
    <Suspense
      fallback={
        <div className="w-full flex items-center justify-center py-16">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
        </div>
      }
    >
      <SignInForm />
    </Suspense>
  );
}
