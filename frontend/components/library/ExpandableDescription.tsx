/**
 * Expandable Description Component
 *
 * Displays truncated text with a clickable "..." indicator that opens
 * a dialog to show the full content. Automatically detects overflow
 * and only shows the expand option when text is actually truncated.
 */

'use client';

import { useState, useRef, useEffect } from 'react';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';
import { cn } from '@/lib/utils';

interface ExpandableDescriptionProps {
  text: string;
  className?: string;
  dialogTitle?: string;
}

export function ExpandableDescription({
  text,
  className,
  dialogTitle = "Description",
}: ExpandableDescriptionProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [isTruncated, setIsTruncated] = useState(false);
  const textRef = useRef<HTMLParagraphElement>(null);

  // Detect if text is truncated
  useEffect(() => {
    const element = textRef.current;
    if (!element) return;

    // Check if scrollHeight is greater than clientHeight
    // This indicates the text is being truncated
    const checkTruncation = () => {
      const truncated = element.scrollHeight > element.clientHeight;
      setIsTruncated(truncated);
    };

    // Initial check
    checkTruncation();

    // Re-check on window resize
    window.addEventListener('resize', checkTruncation);
    return () => window.removeEventListener('resize', checkTruncation);
  }, [text]);

  return (
    <>
      <div className="relative">
        <p
          ref={textRef}
          className={cn(
            'text-muted-foreground line-clamp-3',
            className
          )}
        >
          {text}
        </p>

        {isTruncated && (
          <button
            onClick={() => setIsOpen(true)}
            className="inline-flex items-center gap-1 text-emerald-500 hover:text-emerald-400 transition-colors font-medium ml-1 cursor-pointer group mt-1"
            aria-label="Read full description"
          >
            <span className="group-hover:scale-110 transition-transform">...</span>
            <span className="text-xs underline underline-offset-2 opacity-0 group-hover:opacity-100 transition-opacity">
              read more
            </span>
          </button>
        )}
      </div>

      <Dialog open={isOpen} onOpenChange={setIsOpen}>
        <DialogContent className="max-w-2xl max-h-[80vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle className="text-2xl font-bold" style={{ fontFamily: 'var(--font-clash)' }}>
              {dialogTitle}
            </DialogTitle>
          </DialogHeader>
          <DialogDescription asChild>
            <div className="prose prose-sm dark:prose-invert max-w-none">
              <p className="text-foreground whitespace-pre-wrap leading-relaxed">
                {text}
              </p>
            </div>
          </DialogDescription>
        </DialogContent>
      </Dialog>
    </>
  );
}
