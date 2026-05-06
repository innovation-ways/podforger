/**
 * DeleteAccountSection Component
 * F092: User Profile Deletion
 *
 * A danger zone section for account deletion with:
 * - Red warning styling
 * - Multi-step confirmation dialog
 * - Password verification
 * - Active subscription blocking
 */

'use client';

import { useState, useCallback } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { useDeleteAccount, parseDeleteAccountError, isValidDeleteConfirmation } from '@/lib/hooks/useDeleteAccount';
import { useUserTier } from '@/lib/hooks/useUserTier';
import {
  Trash2,
  AlertTriangle,
  Loader2,
  XCircle,
  Shield,
} from 'lucide-react';
import { cn } from '@/lib/utils';

// ============================================================================
// Types
// ============================================================================

interface DeleteAccountSectionProps {
  /** Additional class name for the container */
  className?: string;
}

// ============================================================================
// Constants
// ============================================================================

const CONFIRMATION_TEXT = 'DELETE MY ACCOUNT';

const DATA_TO_BE_DELETED = [
  'Your profile information (email, name, settings)',
  'All podcasts you created',
  'All episodes and their audio files',
  'All schedules and automations',
  'Your notification history',
  'Any subscription or payment data',
];

// ============================================================================
// Component
// ============================================================================

/**
 * DeleteAccountSection - Danger zone for account deletion
 *
 * Provides a secure account deletion flow with:
 * 1. Initial warning and delete button
 * 2. Confirmation dialog with warnings
 * 3. Password verification
 * 4. Confirmation text ("DELETE MY ACCOUNT")
 * 5. Optional reason input
 *
 * @example
 * <DeleteAccountSection className="mt-8" />
 */
export function DeleteAccountSection({ className }: DeleteAccountSectionProps) {
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [step, setStep] = useState<'warning' | 'confirm'>('warning');
  const [password, setPassword] = useState('');
  const [confirmText, setConfirmText] = useState('');
  const [reason, setReason] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [subscriptionError, setSubscriptionError] = useState<{
    message: string;
    endDate?: string;
  } | null>(null);

  const deleteAccount = useDeleteAccount();
  const { isPro, isCreator } = useUserTier();
  const hasPaidTier = isPro || isCreator;

  // Reset form state when dialog closes
  const handleDialogChange = useCallback((open: boolean) => {
    if (!open) {
      // Reset all state when closing
      setStep('warning');
      setPassword('');
      setConfirmText('');
      setReason('');
      setError(null);
      setSubscriptionError(null);
    }
    setIsDialogOpen(open);
  }, []);

  // Proceed from warning to confirmation step
  const handleProceed = useCallback(() => {
    setStep('confirm');
    setError(null);
  }, []);

  // Go back to warning step
  const handleBack = useCallback(() => {
    setStep('warning');
    setError(null);
  }, []);

  // Handle final deletion
  const handleDelete = useCallback(async () => {
    // Validate confirmation text
    if (!isValidDeleteConfirmation(confirmText)) {
      setError('Please type "DELETE MY ACCOUNT" exactly to confirm.');
      return;
    }

    // Validate password
    if (!password.trim()) {
      setError('Please enter your password.');
      return;
    }

    setError(null);
    setSubscriptionError(null);

    deleteAccount.mutate(
      { password, reason: reason.trim() || undefined },
      {
        onError: (err) => {
          const parsed = parseDeleteAccountError(err);

          if (parsed.type === 'invalid_password') {
            setError(parsed.message);
          } else if (parsed.type === 'active_subscription') {
            setSubscriptionError({
              message: parsed.message,
              endDate: parsed.subscriptionEndDate,
            });
          } else {
            setError(parsed.message);
          }
        },
      }
    );
  }, [confirmText, password, reason, deleteAccount]);

  const isConfirmDisabled =
    !isValidDeleteConfirmation(confirmText) ||
    !password.trim() ||
    deleteAccount.isPending;

  return (
    <div
      className={cn(
        "rounded-xl border border-red-500/30 bg-red-500/[0.05]",
        "transition-all duration-300",
        className
      )}
      data-testid="delete-account-section"
    >
      {/* Section Header */}
      <div className="p-6">
        <div className="flex items-start gap-3 mb-4">
          <div className="p-2 rounded-lg bg-red-500/20 text-red-400">
            <AlertTriangle className="w-4 h-4" />
          </div>
          <div>
            <h2 className="text-base font-semibold tracking-tight text-red-400">
              Danger Zone
            </h2>
            <p className="text-sm text-muted-foreground mt-0.5">
              Permanently delete your account and all data
            </p>
          </div>
        </div>

        {/* Warning Text */}
        <div className="mb-5 p-4 rounded-lg bg-red-500/10 border border-red-500/20">
          <div className="flex gap-3">
            <XCircle className="w-5 h-5 text-red-400 shrink-0 mt-0.5" />
            <div className="text-sm text-red-300/90">
              <p className="font-medium mb-2">
                Deleting your account is permanent and cannot be undone.
              </p>
              <p className="text-red-300/70">
                All your podcasts, episodes, schedules, and settings will be permanently removed.
              </p>
            </div>
          </div>
        </div>

        {/* Paid Tier Warning */}
        {hasPaidTier && (
          <Alert className="mb-5 border-amber-500/50 bg-amber-500/10">
            <Shield className="h-4 w-4 text-amber-400" />
            <AlertDescription className="text-amber-300/90">
              You are on a paid plan. If you have an active subscription, please cancel it
              from the Billing page before deleting your account.
            </AlertDescription>
          </Alert>
        )}

        {/* Delete Button */}
        <Button
          variant="destructive"
          onClick={() => setIsDialogOpen(true)}
          className="bg-red-600 hover:bg-red-700 text-white font-medium"
          data-testid="delete-account-button"
        >
          <Trash2 className="w-4 h-4 mr-2" />
          Delete My Account
        </Button>
      </div>

      {/* Confirmation Dialog */}
      <AlertDialog open={isDialogOpen} onOpenChange={handleDialogChange}>
        <AlertDialogContent className="bg-card border-red-500/30 max-w-md">
          <AlertDialogHeader>
            <AlertDialogTitle className="text-red-400 flex items-center gap-2">
              <AlertTriangle className="w-5 h-5" />
              {step === 'warning' ? 'Delete Your Account?' : 'Confirm Deletion'}
            </AlertDialogTitle>
          </AlertDialogHeader>

          {step === 'warning' ? (
            <>
              <AlertDialogDescription className="text-muted-foreground">
                <p className="mb-4">
                  This action <span className="text-red-400 font-medium">cannot be undone</span>.
                  All of your data will be permanently deleted, including:
                </p>
                <ul className="space-y-2 mb-4">
                  {DATA_TO_BE_DELETED.map((item, index) => (
                    <li key={index} className="flex items-start gap-2 text-sm">
                      <span className="text-red-400 mt-0.5">•</span>
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
                <p className="text-amber-400/90 text-sm">
                  Are you absolutely sure you want to continue?
                </p>
              </AlertDialogDescription>

              <AlertDialogFooter className="mt-4">
                <AlertDialogCancel className="border-white/10">
                  Cancel
                </AlertDialogCancel>
                <Button
                  variant="destructive"
                  onClick={handleProceed}
                  className="bg-red-600 hover:bg-red-700"
                  data-testid="proceed-button"
                >
                  Yes, I want to delete my account
                </Button>
              </AlertDialogFooter>
            </>
          ) : (
            <>
              <div className="space-y-4 py-2">
                {/* Subscription Error */}
                {subscriptionError && (
                  <Alert variant="destructive" className="border-red-500/50 bg-red-500/10">
                    <Shield className="h-4 w-4" />
                    <AlertDescription>
                      {subscriptionError.message}
                      {subscriptionError.endDate && (
                        <span className="block mt-1 text-sm opacity-80">
                          Your subscription ends on: {new Date(subscriptionError.endDate).toLocaleDateString()}
                        </span>
                      )}
                    </AlertDescription>
                  </Alert>
                )}

                {/* Generic Error */}
                {error && !subscriptionError && (
                  <Alert variant="destructive" className="border-red-500/50 bg-red-500/10">
                    <XCircle className="h-4 w-4" />
                    <AlertDescription>{error}</AlertDescription>
                  </Alert>
                )}

                {/* Password Input */}
                <div className="space-y-2">
                  <Label htmlFor="delete-password" className="text-sm font-medium">
                    Enter your password to confirm
                  </Label>
                  <Input
                    id="delete-password"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Your current password"
                    className="bg-white/[0.03] border-red-500/30 focus:border-red-500/50"
                    data-testid="delete-password-input"
                    autoComplete="current-password"
                  />
                </div>

                {/* Confirmation Text Input */}
                <div className="space-y-2">
                  <Label htmlFor="confirm-text" className="text-sm font-medium">
                    Type <span className="text-red-400 font-mono">{CONFIRMATION_TEXT}</span> to confirm
                  </Label>
                  <Input
                    id="confirm-text"
                    type="text"
                    value={confirmText}
                    onChange={(e) => setConfirmText(e.target.value)}
                    placeholder={CONFIRMATION_TEXT}
                    className={cn(
                      "bg-white/[0.03] border-red-500/30 focus:border-red-500/50 font-mono",
                      isValidDeleteConfirmation(confirmText) && "border-green-500/50"
                    )}
                    data-testid="confirm-text-input"
                    autoComplete="off"
                    spellCheck={false}
                  />
                  {confirmText && !isValidDeleteConfirmation(confirmText) && (
                    <p className="text-xs text-red-400">
                      Text doesn&apos;t match. Please type exactly: {CONFIRMATION_TEXT}
                    </p>
                  )}
                </div>

                {/* Reason Input (Optional) */}
                <div className="space-y-2">
                  <Label htmlFor="delete-reason" className="text-sm font-medium text-muted-foreground">
                    Why are you leaving? (optional)
                  </Label>
                  <Textarea
                    id="delete-reason"
                    value={reason}
                    onChange={(e) => setReason(e.target.value)}
                    placeholder="Help us improve by sharing your reason..."
                    className="bg-white/[0.03] border-white/10 focus:border-white/20 resize-none h-20"
                    data-testid="delete-reason-input"
                    maxLength={500}
                  />
                </div>
              </div>

              <AlertDialogFooter className="mt-2">
                <Button
                  variant="ghost"
                  onClick={handleBack}
                  disabled={deleteAccount.isPending}
                  className="text-muted-foreground"
                >
                  Back
                </Button>
                <Button
                  variant="destructive"
                  onClick={handleDelete}
                  disabled={isConfirmDisabled}
                  className="bg-red-600 hover:bg-red-700"
                  data-testid="confirm-delete-button"
                >
                  {deleteAccount.isPending ? (
                    <>
                      <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                      Deleting...
                    </>
                  ) : (
                    <>
                      <Trash2 className="w-4 h-4 mr-2" />
                      Permanently Delete Account
                    </>
                  )}
                </Button>
              </AlertDialogFooter>
            </>
          )}
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}

export default DeleteAccountSection;
