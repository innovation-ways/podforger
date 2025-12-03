'use client';

/**
 * Persistent banner shown to unverified users.
 *
 * Features:
 * - Visible on all dashboard pages
 * - Dismissible (hides for session, reappears on reload)
 * - Resend email button with cooldown timer
 * - Accessible (keyboard navigation, screen reader support)
 */

import { useState, useEffect } from 'react';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { AlertCircle, Mail, X } from 'lucide-react';
import { useAuth, useResendVerificationEmail } from '@/lib/hooks/useAuth';
import { toast } from 'sonner';

export function VerificationBanner() {
  const { user } = useAuth();
  const [isDismissed, setIsDismissed] = useState(false);
  const [cooldownSeconds, setCooldownSeconds] = useState(0);

  const resendMutation = useResendVerificationEmail();

  // Check if user is verified
  const isVerified = user?.isVerified ?? true;

  // Check session storage for dismissed state
  useEffect(() => {
    if (typeof window !== 'undefined') {
      const dismissed = sessionStorage.getItem('verification-banner-dismissed');
      if (dismissed === 'true') {
        setIsDismissed(true);
      }
    }
  }, []);

  // Cooldown timer - MUST be before any conditional returns to follow React hooks rules
  useEffect(() => {
    if (cooldownSeconds > 0) {
      const timer = setTimeout(() => setCooldownSeconds(cooldownSeconds - 1), 1000);
      return () => clearTimeout(timer);
    }
  }, [cooldownSeconds]);

  // Don't show if verified or dismissed
  if (isVerified || isDismissed || !user) {
    return null;
  }

  const handleResend = async () => {
    try {
      await resendMutation.mutateAsync();
      toast.success('Verification email sent! Check your inbox.');
      setCooldownSeconds(60); // 60-second cooldown
    } catch (error: any) {
      const errorMessage = error.message || 'Failed to send verification email. Please try again.';

      if (errorMessage.includes('429') || errorMessage.includes('rate limit')) {
        toast.error('Too many requests. Please wait before trying again.');
      } else {
        toast.error(errorMessage);
      }
    }
  };

  const handleDismiss = () => {
    setIsDismissed(true);
    if (typeof window !== 'undefined') {
      sessionStorage.setItem('verification-banner-dismissed', 'true');
    }
  };

  return (
    <Alert
      variant="warning"
      className="mb-4 border-orange-200 bg-orange-50 dark:bg-orange-950/20"
      role="alert"
      aria-live="polite"
    >
      <AlertCircle className="h-4 w-4 text-orange-600 dark:text-orange-400" />
      <AlertDescription className="flex items-center justify-between">
        <div className="flex-1">
          <p className="text-sm font-medium text-orange-800 dark:text-orange-200">
            Please verify your email address
          </p>
          <p className="text-sm text-orange-700 dark:text-orange-300">
            Check your inbox for the verification email. You'll need to verify before creating content.
          </p>
        </div>

        <div className="flex items-center gap-2 ml-4">
          <Button
            size="sm"
            variant="outline"
            onClick={handleResend}
            disabled={cooldownSeconds > 0 || resendMutation.isPending}
            className="border-orange-300 hover:bg-orange-100 dark:hover:bg-orange-900"
          >
            <Mail className="mr-2 h-3 w-3" />
            {cooldownSeconds > 0
              ? `Resend (${cooldownSeconds}s)`
              : resendMutation.isPending
              ? 'Sending...'
              : 'Resend email'
            }
          </Button>

          <Button
            size="sm"
            variant="ghost"
            onClick={handleDismiss}
            className="h-8 w-8 p-0"
            aria-label="Dismiss verification reminder"
          >
            <X className="h-4 w-4" />
          </Button>
        </div>
      </AlertDescription>
    </Alert>
  );
}
