'use client';

import { useState } from 'react';
import { Mail, CheckCircle2, Loader2, Sparkles } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { submitFeedback } from '@/lib/api/feedback';
import { toast } from 'sonner';

interface NewsletterSubscriptionProps {
  className?: string;
  variant?: 'default' | 'compact';
}

export function NewsletterSubscription({
  className,
  variant = 'default'
}: NewsletterSubscriptionProps) {
  const [email, setEmail] = useState('');
  const [isSuccess, setIsSuccess] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [validationError, setValidationError] = useState('');

  const validateEmail = (email: string): boolean => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setValidationError('');

    if (!email.trim()) {
      setValidationError('Please enter your email address');
      return;
    }

    if (!validateEmail(email)) {
      setValidationError('Please enter a valid email address');
      return;
    }

    setIsLoading(true);
    try {
      const response = await submitFeedback({
        feedbackType: 'newsletter',
        email: email.trim(),
        message: 'Newsletter subscription from landing page',
        sourcePage: typeof window !== 'undefined' ? window.location.pathname : '/',
      });
      setIsSuccess(true);
      setEmail('');
      toast.success('Thank you for your subscription!');
    } catch (error) {
      if (error instanceof Error && 'response' in error) {
        const err = error as Error & { response?: { status: number } };
        if (err.response?.status === 429) {
          toast.error('Too many submissions. Please try again later.');
        } else {
          toast.error('Failed to subscribe. Please try again.');
        }
      } else {
        toast.error('Failed to subscribe. Please try again.');
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleNewSubscription = () => {
    setIsSuccess(false);
  };

  if (variant === 'compact') {
    return (
      <div className={cn('relative', className)}>
        {isSuccess ? (
          <div className="flex items-center gap-3 py-2.5 px-4 rounded-xl bg-primary/10 border border-primary/20 animate-in fade-in slide-in-from-bottom-2 duration-300">
            <CheckCircle2 className="w-5 h-5 text-primary flex-shrink-0" />
            <span className="text-sm font-medium text-primary">Subscribed!</span>
            <button
              onClick={handleNewSubscription}
              className="ml-auto text-xs text-muted-foreground hover:text-foreground transition-colors"
            >
              Add another
            </button>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="relative">
            <input
              type="email"
              value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                setValidationError('');
              }}
              placeholder="Enter your email"
              className={cn(
                'input-sonic pr-32 w-full border border-gray-300 dark:border-border/50',
                validationError && 'border-destructive focus:ring-destructive'
              )}
              disabled={isLoading}
              aria-label="Email address for newsletter"
              aria-invalid={!!validationError}
            />
            <Button
              type="submit"
              size="sm"
              disabled={isLoading}
              className="absolute right-1.5 top-1/2 -translate-y-1/2 rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
            >
              {isLoading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                'Subscribe'
              )}
            </Button>
            {validationError && (
              <p className="text-xs text-destructive mt-1.5">{validationError}</p>
            )}
          </form>
        )}
      </div>
    );
  }

  return (
    <div className={cn('space-y-4', className)}>
      {/* Header with value proposition */}
      <div className="space-y-2">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center">
            <Mail className="w-4 h-4 text-primary" />
          </div>
          <h3 className="text-sm font-semibold">Stay Updated</h3>
        </div>
        <p className="text-sm text-muted-foreground leading-relaxed">
          Get the latest PodForger news, feature updates, and tips delivered to your inbox.
        </p>
      </div>

      {isSuccess ? (
        <div className="relative overflow-hidden rounded-xl bg-gradient-to-br from-primary/10 via-primary/5 to-transparent border border-primary/20 p-5 animate-in fade-in slide-in-from-bottom-4 duration-500">
          {/* Decorative background elements */}
          <div className="absolute top-0 right-0 w-32 h-32 bg-primary/10 rounded-full blur-3xl -translate-y-1/2 translate-x-1/2" />
          <div className="absolute bottom-0 left-0 w-24 h-24 bg-primary/5 rounded-full blur-2xl translate-y-1/2 -translate-x-1/2" />

          <div className="relative flex flex-col items-center text-center space-y-3">
            <div className="w-12 h-12 rounded-full bg-primary/20 flex items-center justify-center animate-in zoom-in duration-500 delay-150">
              <CheckCircle2 className="w-6 h-6 text-primary" />
            </div>

            <div className="space-y-1">
              <h4 className="font-semibold text-foreground">You're subscribed!</h4>
              <p className="text-sm text-muted-foreground max-w-xs">
                Thanks for joining! We'll keep you updated with the latest PodForger news and features.
              </p>
            </div>

            <button
              onClick={handleNewSubscription}
              className="text-xs text-primary hover:text-primary/80 font-medium transition-colors"
            >
              Subscribe another email
            </button>
          </div>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-3">
          <div className="relative group">
            <div className="absolute -inset-0.5 bg-gradient-to-r from-primary/20 to-primary/5 rounded-xl opacity-0 group-hover:opacity-100 transition-opacity duration-300 blur-sm" />
            <div className="relative">
              <input
                type="email"
                value={email}
                onChange={(e) => {
                  setEmail(e.target.value);
                  setValidationError('');
                }}
                placeholder="your@email.com"
                className={cn(
                  'w-full px-4 py-3 rounded-xl',
                  'bg-card border border-border/50',
                  'text-sm placeholder:text-muted-foreground/50',
                  'focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary/50',
                  'transition-all duration-200',
                  validationError && 'border-destructive focus:ring-destructive/30 focus:border-destructive'
                )}
                disabled={isLoading}
                aria-label="Email address for newsletter subscription"
                aria-invalid={!!validationError}
                aria-describedby={validationError ? 'email-error' : undefined}
              />
            </div>
          </div>

          {validationError && (
            <p id="email-error" className="text-xs text-destructive flex items-center gap-1">
              <span className="inline-block w-1 h-1 rounded-full bg-destructive" />
              {validationError}
            </p>
          )}

          <Button
            type="submit"
            disabled={isLoading}
            className={cn(
              'w-full rounded-xl py-3 font-medium',
              'bg-primary text-primary-foreground',
              'hover:bg-primary/90 hover:shadow-lg hover:shadow-primary/20',
              'disabled:opacity-50 disabled:cursor-not-allowed',
              'transition-all duration-200'
            )}
          >
            {isLoading ? (
              <span className="flex items-center gap-2">
                <Loader2 className="w-4 h-4 animate-spin" />
                Subscribing...
              </span>
            ) : (
              <span className="flex items-center gap-2">
                <Sparkles className="w-4 h-4" />
                Subscribe to Newsletter
              </span>
            )}
          </Button>

          <p className="text-xs text-muted-foreground/70 text-center">
            No spam, unsubscribe anytime.
          </p>
        </form>
      )}
    </div>
  );
}
