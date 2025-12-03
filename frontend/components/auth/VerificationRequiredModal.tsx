'use client';

/**
 * Modal shown when unverified user tries to create content.
 *
 * Triggered by 403 error with error code "email_not_verified"
 */

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Mail, Settings } from 'lucide-react';
import { useRouter } from 'next/navigation';
import { useResendVerificationEmail } from '@/lib/hooks/useAuth';
import { toast } from 'sonner';

interface VerificationRequiredModalProps {
  isOpen: boolean;
  onClose: () => void;
  userEmail?: string;
}

export function VerificationRequiredModal({
  isOpen,
  onClose,
  userEmail,
}: VerificationRequiredModalProps) {
  const router = useRouter();
  const resendMutation = useResendVerificationEmail();

  const handleResend = async () => {
    try {
      await resendMutation.mutateAsync();
      toast.success('Verification email sent! Check your inbox.');
      onClose();
    } catch (error: any) {
      const errorMessage = error.message || 'Failed to send verification email.';

      if (errorMessage.includes('429') || errorMessage.includes('rate limit')) {
        toast.error('Too many requests. Please wait before trying again.');
      } else {
        toast.error(errorMessage);
      }
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Mail className="h-5 w-5 text-orange-500" />
            Email Verification Required
          </DialogTitle>
          <DialogDescription className="space-y-2 pt-2" asChild>
            <div>
              <span className="block">
                Please verify your email address before creating content.
              </span>
              {userEmail && (
                <span className="block text-sm">
                  We sent a verification email to <strong>{userEmail}</strong>
                </span>
              )}
            </div>
          </DialogDescription>
        </DialogHeader>

        <DialogFooter className="flex-col sm:flex-row gap-2">
          <Button
            variant="outline"
            onClick={() => {
              router.push('/dashboard/settings');
              onClose();
            }}
            className="w-full sm:w-auto"
          >
            <Settings className="mr-2 h-4 w-4" />
            Go to Settings
          </Button>

          <Button
            onClick={handleResend}
            disabled={resendMutation.isPending}
            className="w-full sm:w-auto"
          >
            <Mail className="mr-2 h-4 w-4" />
            {resendMutation.isPending ? 'Sending...' : 'Resend Verification Email'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
