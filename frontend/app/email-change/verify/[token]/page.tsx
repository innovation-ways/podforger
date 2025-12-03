'use client';

/**
 * Email change verification page (NEW email).
 *
 * URL: /email-change/verify/{token}
 */

import { useEffect, useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { CheckCircle, XCircle, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { useVerifyEmailChange } from '@/lib/hooks/useUsers';
import { toast } from 'sonner';

export default function VerifyEmailChangePage() {
  const router = useRouter();
  const params = useParams();
  const [status, setStatus] = useState<'loading' | 'success' | 'error'>('loading');
  const [newEmail, setNewEmail] = useState<string>('');

  const verifyMutation = useVerifyEmailChange();

  useEffect(() => {
    const token = params?.token as string;

    if (!token) {
      setStatus('error');
      return;
    }

    // Call API to verify email change
    verifyMutation.mutate(token, {
      onSuccess: (data) => {
        setStatus('success');
        setNewEmail(data.email);
        toast.success(`Email updated to ${data.email}`);
      },
      onError: (error: any) => {
        setStatus('error');
        const errorMessage = error.message || 'Verification failed';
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
              <CardTitle>Verifying your new email...</CardTitle>
            </>
          )}

          {status === 'success' && (
            <>
              <CheckCircle className="h-12 w-12 mx-auto mb-4 text-green-500" />
              <CardTitle>Email Updated Successfully!</CardTitle>
              <CardDescription>
                {newEmail ? `Your email address has been changed to ${newEmail}` : 'Your email address has been changed'}
              </CardDescription>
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
          <Button onClick={() => router.push('/dashboard/settings')} className="w-full">
            Go to Settings
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
