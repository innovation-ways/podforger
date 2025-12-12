'use client';

import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useSession } from 'next-auth/react';
import { useSubmitFeedback } from '@/lib/hooks/useFeedback';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { cn } from '@/lib/utils';

export interface FeedbackFormProps {
  /**
   * Type of feedback being submitted
   */
  feedbackType: string;
  /**
   * Product interest for waitlist type
   */
  productInterest?: string;
  /**
   * Callback when form is successfully submitted
   */
  onSuccess: () => void;
  /**
   * Callback when form is cancelled
   */
  onCancel: () => void;
}

// Schema for form validation - message is required
const feedbackSchema = z.object({
  message: z.string().min(1, 'Please enter a message').max(10000, 'Message is too long'),
});

type FeedbackFormData = z.infer<typeof feedbackSchema>;

/**
 * FeedbackForm Component (F080)
 *
 * Streamlined form with just the message field.
 * Email is captured automatically from the user session.
 */
export function FeedbackForm({
  feedbackType,
  productInterest,
  onSuccess,
  onCancel,
}: FeedbackFormProps) {
  const { data: session } = useSession();
  const { mutate: submit, isPending } = useSubmitFeedback();

  const form = useForm<FeedbackFormData>({
    resolver: zodResolver(feedbackSchema),
    defaultValues: {
      message: '',
    },
  });

  const onSubmit = (data: FeedbackFormData) => {
    submit(
      {
        feedbackType,
        email: session?.user?.email || 'anonymous@user.com',
        message: data.message,
        productInterest,
        sourcePage: typeof window !== 'undefined' ? window.location.pathname : undefined,
      },
      {
        onSuccess: () => {
          form.reset();
          onSuccess();
        },
      }
    );
  };

  return (
    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
      {/* Message field with enhanced styling */}
      <div className="space-y-2">
        <Label htmlFor="message" className="text-sm font-medium">
          Your message
        </Label>
        <Textarea
          id="message"
          {...form.register('message')}
          placeholder={getPlaceholder(feedbackType)}
          rows={5}
          className={cn(
            // Enhanced styling for better visibility
            'min-h-[120px] resize-none',
            // Border and background for contrast
            'border-2 border-border/60 bg-background/80',
            // Focus state with green accent (Spotify-inspired)
            'focus:border-primary focus:ring-2 focus:ring-primary/20',
            // Placeholder styling
            'placeholder:text-muted-foreground/60',
            // Hover state
            'hover:border-border/80 transition-colors',
            // Dark mode adjustments
            'dark:bg-zinc-900/50 dark:border-zinc-700',
            'dark:focus:border-emerald-500 dark:focus:ring-emerald-500/20',
            'dark:hover:border-zinc-600'
          )}
        />
        {form.formState.errors.message && (
          <p className="text-sm text-destructive">
            {form.formState.errors.message.message}
          </p>
        )}
      </div>

      {/* Action buttons */}
      <div className="flex justify-end gap-3 pt-2">
        <Button
          type="button"
          variant="ghost"
          onClick={onCancel}
          className="hover:bg-muted/80"
        >
          Cancel
        </Button>
        <Button
          type="submit"
          disabled={isPending}
          className={cn(
            'min-w-[100px]',
            // Spotify-inspired green button
            'bg-emerald-600 hover:bg-emerald-500 text-white',
            'dark:bg-emerald-600 dark:hover:bg-emerald-500'
          )}
        >
          {isPending ? 'Sending...' : 'Send'}
        </Button>
      </div>
    </form>
  );
}

function getPlaceholder(type: string): string {
  switch (type) {
    case 'feedback':
      return 'Share your thoughts on how we can improve...';
    case 'feature':
      return 'Describe the feature you\'d like to see...';
    case 'podforger_issue':
      return 'Describe the issue you encountered (steps to reproduce help us fix it faster)...';
    case 'billing_issue':
      return 'Describe your billing issue...';
    case 'other':
      return 'What\'s on your mind?';
    default:
      return 'Your message...';
  }
}
