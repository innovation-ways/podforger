'use client';

/**
 * Email change cancellation page (OLD email).
 *
 * URL: /email-change/cancel/{token}
 */

import { useEffect, useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { Shield, XCircle, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { useCancelEmailChange } from '@/lib/hooks/useUsers';
import { toast } from 'sonner';

export default function CancelEmailChangePage() {
  const router = useRouter();
  const params = useParams();
  const [status, setStatus] = useState<'loading' | 'success' | 'error'>('loading');

  const cancelMutation = useCancelEmailChange();

  useEffect(() => {
    const token = params?.token as string;

    if (!token) {
      setStatus('error');
      return;
    }

    // Call API to cancel email change
    cancelMutation.mutate(token, {
      onSuccess: () => {
        setStatus('success');
        toast.success('Email change cancelled. Your account is secure.');
      },
      onError: (error: any) => {
        setStatus('error');
        const errorMessage = error.message || 'Cancellation failed';
        toast.error(errorMessage);
      },
    });
  }, [params?.token]);

  return (
    <div className="container max-w-md mx-auto mt-20">
      <Card>
        <CardHeader className="text-center">
          {status === 'loading' && (
            <>
              <Loader2 className="h-12 w-12 mx-auto mb-4 animate-spin text-primary" />
              <CardTitle>Cancelling email change...</CardTitle>
            </>
          )}

          {status === 'success' && (
            <>
              <Shield className="h-12 w-12 mx-auto mb-4 text-green-500" />
              <CardTitle>Email Change Cancelled</CardTitle>
              <CardDescription>Your email address remains unchanged</CardDescription>
            </>
          )}

          {status === 'error' && (
            <>
              <XCircle className="h-12 w-12 mx-auto mb-4 text-red-500" />
              <CardTitle>Cancellation Failed</CardTitle>
              <CardDescription>
                This cancellation link is invalid or has already been used
              </CardDescription>
            </>
          )}
        </CardHeader>

        <CardContent className="space-y-4">
          {status === 'success' && (
            <Alert>
              <AlertDescription>
                We've logged this security event. If you didn't request an email change,
                we recommend updating your password immediately.
              </AlertDescription>
            </Alert>
          )}

          <div className="flex gap-2">
            <Button
              onClick={() => router.push('/dashboard/settings')}
              className="flex-1"
            >
              Go to Settings
            </Button>

            {status === 'success' && (
              <Button
                variant="outline"
                onClick={() => router.push('/dashboard/settings')}
                className="flex-1"
              >
                Update Password
              </Button>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
