'use client';

/**
 * Email change form in Settings page.
 *
 * Features:
 * - Email validation
 * - Confirmation modal explaining double verification
 * - Rate limit error handling
 */

import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Button } from '@/components/ui/button';
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Mail, AlertTriangle } from 'lucide-react';
import { useRequestEmailChange } from '@/lib/hooks/useUsers';
import { toast } from 'sonner';

const emailSchema = z.object({
  newEmail: z.string().email('Please enter a valid email address'),
  confirmEmail: z.string().email('Please enter a valid email address'),
}).refine(data => data.newEmail === data.confirmEmail, {
  message: "Email addresses don't match",
  path: ['confirmEmail'],
});

type EmailFormValues = z.infer<typeof emailSchema>;

interface EmailChangeFormProps {
  currentEmail: string;
}

export function EmailChangeForm({ currentEmail }: EmailChangeFormProps) {
  const [showConfirmDialog, setShowConfirmDialog] = useState(false);
  const [newEmail, setNewEmail] = useState('');

  const requestMutation = useRequestEmailChange();

  const form = useForm<EmailFormValues>({
    resolver: zodResolver(emailSchema),
    defaultValues: {
      newEmail: '',
      confirmEmail: '',
    },
  });

  const onSubmit = (values: EmailFormValues) => {
    setNewEmail(values.newEmail);
    setShowConfirmDialog(true);
  };

  const handleConfirm = async () => {
    try {
      await requestMutation.mutateAsync({ new_email: newEmail });
      toast.success('Verification emails sent! Check both your old and new email.');
      setShowConfirmDialog(false);
      form.reset();
    } catch (error: any) {
      setShowConfirmDialog(false);

      const errorMessage = error.message || 'Failed to request email change. Please try again.';

      if (errorMessage.includes('429') || errorMessage.includes('rate limit')) {
        toast.error('Rate limit exceeded. You can only change your email 3 times per week.');
      } else if (errorMessage.includes('400') || errorMessage.includes('already in use')) {
        toast.error('This email address is already in use.');
      } else {
        toast.error(errorMessage);
      }
    }
  };

  return (
    <>
      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
          <div className="rounded-lg border p-4">
            <p className="text-sm text-muted-foreground mb-2">Current email</p>
            <p className="font-medium">{currentEmail}</p>
          </div>

          <FormField
            control={form.control}
            name="newEmail"
            render={({ field }) => (
              <FormItem>
                <FormLabel>New email address</FormLabel>
                <FormControl>
                  <Input
                    type="email"
                    placeholder="newemail@example.com"
                    {...field}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="confirmEmail"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Confirm new email</FormLabel>
                <FormControl>
                  <Input
                    type="email"
                    placeholder="newemail@example.com"
                    {...field}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <Alert variant="warning">
            <AlertTriangle className="h-4 w-4" />
            <AlertDescription className="text-sm">
              After submitting, you'll receive verification emails at both your old and new addresses.
              Your email won't change until you verify the new address.
            </AlertDescription>
          </Alert>

          <Button type="submit" disabled={requestMutation.isPending}>
            <Mail className="mr-2 h-4 w-4" />
            {requestMutation.isPending ? 'Requesting...' : 'Change Email'}
          </Button>
        </form>
      </Form>

      {/* Confirmation Dialog */}
      <Dialog open={showConfirmDialog} onOpenChange={setShowConfirmDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Confirm Email Change</DialogTitle>
            <DialogDescription className="space-y-2 pt-2">
              <p>
                You're about to change your email from:
              </p>
              <div className="rounded-lg bg-muted p-3 space-y-1 text-sm">
                <p><strong>Old:</strong> {currentEmail}</p>
                <p><strong>New:</strong> {newEmail}</p>
              </div>
              <p className="text-sm">
                We'll send verification emails to <strong>both</strong> addresses:
              </p>
              <ul className="list-disc list-inside text-sm space-y-1">
                <li><strong>New email:</strong> Click to verify and complete the change</li>
                <li><strong>Old email:</strong> Notification with cancellation link</li>
              </ul>
              <Alert variant="warning" className="mt-4">
                <AlertTriangle className="h-4 w-4" />
                <AlertDescription className="text-sm">
                  You won't be able to create content until you verify the new email.
                </AlertDescription>
              </Alert>
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setShowConfirmDialog(false)}
            >
              Cancel
            </Button>
            <Button
              onClick={handleConfirm}
              disabled={requestMutation.isPending}
            >
              {requestMutation.isPending ? 'Sending...' : 'Send Verification Emails'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
