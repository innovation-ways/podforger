'use client';

import { useState } from 'react';
import { MessageSquare } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { FeedbackModal } from './FeedbackModal';

export interface FeedbackButtonProps {
  /**
   * Type of feedback to collect
   * @default 'feedback'
   */
  type?: 'feedback' | 'newsletter' | 'waitlist' | 'contact' | 'issue' | string;
  /**
   * Product interest for waitlist type (e.g., 'creator_tier')
   */
  productInterest?: string;
  /**
   * Custom button text (ignored if children provided)
   */
  buttonText?: string;
  /**
   * Button variant
   * @default 'default'
   */
  variant?: 'default' | 'destructive' | 'outline' | 'secondary' | 'ghost' | 'link';
  /**
   * Button size
   * @default 'default'
   */
  size?: 'default' | 'sm' | 'lg' | 'icon';
  /**
   * Additional CSS classes
   */
  className?: string;
  /**
   * Custom button content (overrides default icon + text)
   */
  children?: React.ReactNode;
}

/**
 * FeedbackButton Component (F080)
 *
 * A reusable button that opens a feedback modal.
 * Can be placed anywhere in the app with different configurations.
 *
 * @example
 * // Dashboard navbar - icon only
 * <FeedbackButton variant="ghost" size="icon">
 *   <MessageSquare className="h-5 w-5" />
 * </FeedbackButton>
 *
 * @example
 * // Pricing page - waitlist for Creator tier
 * <FeedbackButton
 *   type="waitlist"
 *   productInterest="creator_tier"
 *   buttonText="Notify me when available"
 *   variant="outline"
 * />
 *
 * @example
 * // Footer - contact
 * <FeedbackButton type="contact" buttonText="Get in Touch" />
 */
export function FeedbackButton({
  type = 'feedback',
  productInterest,
  buttonText,
  variant = 'default',
  size = 'default',
  className,
  children,
}: FeedbackButtonProps) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <>
      <Button
        variant={variant}
        size={size}
        onClick={() => setIsOpen(true)}
        className={className}
      >
        {children ?? (
          <>
            <MessageSquare className="h-4 w-4 mr-2" />
            {buttonText ?? 'Send Feedback'}
          </>
        )}
      </Button>
      <FeedbackModal
        open={isOpen}
        onOpenChange={setIsOpen}
        feedbackType={type}
        productInterest={productInterest}
      />
    </>
  );
}
