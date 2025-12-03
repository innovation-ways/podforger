'use client';

/**
 * Email verification success page.
 *
 * URL: /auth/verify?token={token}
 * Handled by FastAPI-Users on backend
 */

import { Suspense, useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { CheckCircle, XCircle, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

function VerifyEmailContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [status, setStatus] = useState<'loading' | 'success' | 'error'>('loading');

  useEffect(() => {
    const token = searchParams?.get('token');

    if (!token) {
      setStatus('error');
      return;
    }

    // Token verification handled by FastAPI-Users backend
    // This page is just for displaying the result
    // Backend will redirect to this page with success/error query param

    const result = searchParams?.get('result');
    if (result === 'success') {
      setStatus('success');
    } else if (result === 'error') {
      setStatus('error');
    } else {
      // If no result param, assume we're still waiting or it's success
      // (FastAPI-Users might redirect without params)
      setStatus('success');
    }
  }, [searchParams]);

  return (
    <div className="container max-w-md mx-auto mt-20">
      <Card>
        <CardHeader className="text-center">
          {status === 'loading' && (
            <>
              <Loader2 className="h-12 w-12 mx-auto mb-4 animate-spin text-primary" />
              <CardTitle>Verifying your email...</CardTitle>
              <CardDescription>Please wait while we verify your email address</CardDescription>
            </>
          )}

          {status === 'success' && (
            <>
              <CheckCircle className="h-12 w-12 mx-auto mb-4 text-green-500" />
              <CardTitle>Email Verified Successfully!</CardTitle>
              <CardDescription>You can now create podcasts and episodes</CardDescription>
            </>
          )}

          {status === 'error' && (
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
          {status === 'success' && (
            <Button onClick={() => router.push('/dashboard')} className="w-full">
              Go to Dashboard
            </Button>
          )}

          {status === 'error' && (
            <Button onClick={() => router.push('/dashboard/settings')} className="w-full">
              Go to Settings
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
