'use client';

import { useState } from 'react';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Label } from '@/components/ui/label';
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
   * Type of feedback to collect (used for initial selection)
   */
  feedbackType: string;
  /**
   * Product interest for waitlist type
   */
  productInterest?: string;
}

// Topic options for the dropdown
export const TOPIC_OPTIONS = [
  { value: 'feedback', label: 'Send Feedback' },
  { value: 'feature', label: 'Propose a new feature' },
  { value: 'podforger_issue', label: 'Report PodForger Issue' },
  { value: 'billing_issue', label: 'Report Billing Issue' },
  { value: 'other', label: 'Other' },
] as const;

export type TopicType = (typeof TOPIC_OPTIONS)[number]['value'];

/**
 * Get the helper text description based on selected topic
 */
function getTopicDescription(topic: TopicType): string {
  switch (topic) {
    case 'feedback':
      return 'Your feedback helps us improve PodForger.';
    case 'feature':
      return 'Have an idea for a new feature? We\'d love to hear it!';
    case 'podforger_issue':
      return 'Experiencing issues with PodForger? Let us know so we can fix it.';
    case 'billing_issue':
      return 'Having billing or payment issues? We\'ll help resolve them quickly.';
    case 'other':
      return 'Have something else on your mind? We\'re all ears.';
    default:
      return 'We\'d love to hear from you.';
  }
}

/**
 * FeedbackModal Component (F080)
 *
 * Dialog wrapper for the feedback form.
 * Displays a topic dropdown and dynamic description based on selection.
 */
export function FeedbackModal({
  open,
  onOpenChange,
  feedbackType,
  productInterest,
}: FeedbackModalProps) {
  // Map incoming feedbackType to our topic options, default to 'feedback'
  const getInitialTopic = (): TopicType => {
    const validTopics = TOPIC_OPTIONS.map(o => o.value);
    if (validTopics.includes(feedbackType as TopicType)) {
      return feedbackType as TopicType;
    }
    return 'feedback';
  };

  const [selectedTopic, setSelectedTopic] = useState<TopicType>(getInitialTopic());

  // Reset topic when modal closes
  const handleOpenChange = (isOpen: boolean) => {
    if (!isOpen) {
      setSelectedTopic(getInitialTopic());
    }
    onOpenChange(isOpen);
  };

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="sm:max-w-[480px]">
        <DialogHeader>
          <DialogTitle className="text-xl font-semibold">Get in touch</DialogTitle>
          <DialogDescription className="text-muted-foreground">
            {getTopicDescription(selectedTopic)}
          </DialogDescription>
        </DialogHeader>

        {/* Topic Selection Dropdown */}
        <div className="space-y-2">
          <Label htmlFor="topic" className="text-sm font-medium">
            What would you like to discuss?
          </Label>
          <Select value={selectedTopic} onValueChange={(value) => setSelectedTopic(value as TopicType)}>
            <SelectTrigger id="topic" className="w-full">
              <SelectValue placeholder="Select a topic" />
            </SelectTrigger>
            <SelectContent>
              {TOPIC_OPTIONS.map((option) => (
                <SelectItem key={option.value} value={option.value}>
                  {option.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <FeedbackForm
          feedbackType={selectedTopic}
          productInterest={productInterest}
          onSuccess={() => handleOpenChange(false)}
          onCancel={() => handleOpenChange(false)}
        />
      </DialogContent>
    </Dialog>
  );
}
