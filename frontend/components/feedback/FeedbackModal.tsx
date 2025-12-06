'use client';

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { FeedbackForm } from './FeedbackForm';

export interface FeedbackModalProps {
  /**
   * Whether the modal is open
   */
  open: boolean;
  /**
   * Callback when open state changes
   */
  onOpenChange: (open: boolean) => void;
  /**
   * Type of feedback to collect
   */
  feedbackType: string;
  /**
   * Product interest for waitlist type
   */
  productInterest?: string;
}

/**
 * FeedbackModal Component (F080)
 *
 * Dialog wrapper for the feedback form.
 * Displays appropriate title and description based on feedback type.
 */
export function FeedbackModal({
  open,
  onOpenChange,
  feedbackType,
  productInterest,
}: FeedbackModalProps) {
  const title = getTitle(feedbackType);
  const description = getDescription(feedbackType);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[425px]">
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>{description}</DialogDescription>
        </DialogHeader>
        <FeedbackForm
          feedbackType={feedbackType}
          productInterest={productInterest}
          onSuccess={() => onOpenChange(false)}
          onCancel={() => onOpenChange(false)}
        />
      </DialogContent>
    </Dialog>
  );
}

function getTitle(type: string): string {
  switch (type) {
    case 'newsletter':
      return 'Subscribe to Updates';
    case 'waitlist':
      return 'Get Notified';
    case 'issue':
      return 'Report an Issue';
    case 'contact':
      return 'Get in Touch';
    default:
      return 'Send Feedback';
  }
}

function getDescription(type: string): string {
  switch (type) {
    case 'newsletter':
      return 'Stay updated with new features and announcements.';
    case 'waitlist':
      return "We'll notify you when this feature is available.";
    case 'issue':
      return 'Help us improve by reporting issues you encounter.';
    case 'contact':
      return "We'd love to hear from you.";
    default:
      return 'Your feedback helps us improve PodForger.';
  }
}
