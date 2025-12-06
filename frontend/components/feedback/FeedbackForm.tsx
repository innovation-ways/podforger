'use client';

import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useSession } from 'next-auth/react';
import { useSubmitFeedback } from '@/lib/hooks/useFeedback';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';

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

// Base schema - message validation handled dynamically
const baseSchema = z.object({
  email: z.string().email('Invalid email address'),
  subject: z.string().max(500).optional(),
  message: z.string().max(10000).optional(),
});

type FeedbackFormData = z.infer<typeof baseSchema>;

/**
 * FeedbackForm Component (F080)
 *
 * Dynamic form that adjusts fields based on feedback type:
 * - feedback: email, message
 * - newsletter: email only
 * - waitlist: email, message (optional)
 * - contact: email, subject, message
 * - issue: email, subject, message
 */
export function FeedbackForm({
  feedbackType,
  productInterest,
  onSuccess,
  onCancel,
}: FeedbackFormProps) {
  const { data: session } = useSession();
  const { mutate: submit, isPending } = useSubmitFeedback();

  const showSubject = ['contact', 'issue'].includes(feedbackType);
  const showMessage = feedbackType !== 'newsletter';
  const isNewsletterOnly = feedbackType === 'newsletter';
  const isWaitlist = feedbackType === 'waitlist';

  // Create schema with conditional message validation
  const schema = baseSchema.refine(
    (data) => {
      // Message required for all types except newsletter and waitlist
      if (isNewsletterOnly || isWaitlist) return true;
      return !!data.message && data.message.length >= 1;
    },
    {
      message: 'Message is required',
      path: ['message'],
    }
  );

  const form = useForm<FeedbackFormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      email: session?.user?.email || '',
      subject: '',
      message: isNewsletterOnly ? 'Newsletter subscription' : '',
    },
  });

  const onSubmit = (data: FeedbackFormData) => {
    submit(
      {
        feedbackType,
        email: session?.user?.email || data.email,
        subject: showSubject ? data.subject : undefined,
        message: isNewsletterOnly ? 'Newsletter subscription' : (data.message || ''),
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
      {/* Email field - readonly if authenticated */}
      <div className="space-y-2">
        <Label htmlFor="email">Email</Label>
        <Input
          id="email"
          type="email"
          {...form.register('email')}
          disabled={!!session?.user?.email}
          placeholder="your@email.com"
        />
        {form.formState.errors.email && (
          <p className="text-sm text-destructive">
            {form.formState.errors.email.message}
          </p>
        )}
      </div>

      {/* Subject field - only for contact/issue */}
      {showSubject && (
        <div className="space-y-2">
          <Label htmlFor="subject">Subject</Label>
          <Input
            id="subject"
            {...form.register('subject')}
            placeholder="Brief description"
          />
          {form.formState.errors.subject && (
            <p className="text-sm text-destructive">
              {form.formState.errors.subject.message}
            </p>
          )}
        </div>
      )}

      {/* Message field - not for newsletter */}
      {showMessage && (
        <div className="space-y-2">
          <Label htmlFor="message">
            {isWaitlist ? 'Message (optional)' : 'Message'}
          </Label>
          <Textarea
            id="message"
            {...form.register('message')}
            placeholder={getPlaceholder(feedbackType)}
            rows={4}
          />
          {form.formState.errors.message && (
            <p className="text-sm text-destructive">
              {form.formState.errors.message.message}
            </p>
          )}
        </div>
      )}

      <div className="flex justify-end gap-2 pt-4">
        <Button type="button" variant="outline" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={isPending}>
          {isPending ? 'Submitting...' : getSubmitLabel(feedbackType)}
        </Button>
      </div>
    </form>
  );
}

function getPlaceholder(type: string): string {
  switch (type) {
    case 'feedback':
      return 'Share your thoughts...';
    case 'issue':
      return 'Describe the issue you encountered...';
    case 'contact':
      return 'How can we help you?';
    case 'waitlist':
      return 'Tell us what interests you most (optional)';
    default:
      return 'Your message...';
  }
}

function getSubmitLabel(type: string): string {
  switch (type) {
    case 'newsletter':
      return 'Subscribe';
    case 'waitlist':
      return 'Notify Me';
    case 'issue':
      return 'Report Issue';
    case 'contact':
      return 'Send Message';
    default:
      return 'Submit Feedback';
  }
}
