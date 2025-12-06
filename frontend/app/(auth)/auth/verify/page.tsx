'use client';

/**
 * Email verification success page.
 *
 * URL: /auth/verify?token={token}
 * Handled by FastAPI-Users on backend
 */

import { Suspense, useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useSession } from 'next-auth/react';
import { CheckCircle, XCircle, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

function VerifyEmailContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { data: session, status: sessionStatus, update } = useSession();
  const [verifyStatus, setVerifyStatus] = useState<'loading' | 'success' | 'error'>('loading');
  const [hasVerified, setHasVerified] = useState(false);

  useEffect(() => {
    const token = searchParams?.get('token');

    if (!token) {
      setVerifyStatus('error');
      return;
    }

    // Only run verification once
    if (hasVerified) return;

    // Call backend to verify the token
    const verifyToken = async () => {
      try {
        // Auth routes are at /auth/, not /api/v1/auth/, so use base URL
        const baseUrl = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace('/api/v1', '');
        const response = await fetch(`${baseUrl}/auth/verify-email?token=${token}`, {
          method: 'GET',
          headers: {
            'Content-Type': 'application/json',
          },
        });

        if (response.ok) {
          setVerifyStatus('success');
          setHasVerified(true);

          // Wait for session status to be determined (not loading)
          // Then decide where to redirect
          const checkSessionAndRedirect = async () => {
            // Small delay to ensure session is checked
            await new Promise(resolve => setTimeout(resolve, 500));

            // Check current session status - 'authenticated' means logged in
            if (sessionStatus === 'authenticated') {
              // User is logged in - update session and redirect to dashboard
              await update(); // Refresh session to get updated is_verified status
              setTimeout(() => {
                window.location.href = '/dashboard';
              }, 1500);
            } else {
              // User is NOT logged in (unauthenticated or still loading)
              // Redirect to signin with success message
              setTimeout(() => {
                window.location.href = '/auth/signin?verified=true';
              }, 1500);
            }
          };

          checkSessionAndRedirect();
        } else {
          setVerifyStatus('error');
        }
      } catch (error) {
        console.error('Verification error:', error);
        setVerifyStatus('error');
      }
    };

    verifyToken();
  }, [searchParams, hasVerified, sessionStatus, update]);

  return (
    <div className="container max-w-md mx-auto mt-20">
      <Card>
        <CardHeader className="text-center">
          {verifyStatus === 'loading' && (
            <>
              <Loader2 className="h-12 w-12 mx-auto mb-4 animate-spin text-primary" />
              <CardTitle>Verifying your email...</CardTitle>
              <CardDescription>Please wait while we verify your email address</CardDescription>
            </>
          )}

          {verifyStatus === 'success' && (
            <>
              <CheckCircle className="h-12 w-12 mx-auto mb-4 text-green-500" />
              <CardTitle>Email Verified Successfully!</CardTitle>
              <CardDescription>
                {sessionStatus === 'authenticated'
                  ? 'Redirecting to dashboard...'
                  : 'Redirecting to sign in...'}
              </CardDescription>
            </>
          )}

          {verifyStatus === 'error' && (
            <>
              <XCircle className="h-12 w-12 mx-auto mb-4 text-red-500" />
              <CardTitle>Verification Failed</CardTitle>
              <CardDescription>
                This verification link is invalid or has expired
              </CardDescription>
            </>
          )}
        </CardHeader>

        <CardContent className="text-center">
          {verifyStatus === 'error' && (
            <Button onClick={() => router.push('/dashboard')} className="w-full">
              Go to Dashboard
            </Button>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export default function VerifyEmailPage() {
  return (
    <Suspense fallback={
      <div className="container max-w-md mx-auto mt-20">
        <Card>
          <CardHeader className="text-center">
            <Loader2 className="h-12 w-12 mx-auto mb-4 animate-spin text-primary" />
            <CardTitle>Loading...</CardTitle>
          </CardHeader>
        </Card>
      </div>
    }>
      <VerifyEmailContent />
    </Suspense>
  );
}
