/**
 * SubscribeButton Component
 * F083: Public Library Subscriptions
 *
 * Toggle button for subscribing/unsubscribing to public podcasts.
 * Shows appropriate state (subscribed/not subscribed) and handles loading.
 */

'use client';

import { Button } from '@/components/ui/button';
import { useSubscriptions, useSubscribe, useUnsubscribe } from '@/lib/hooks/useSubscriptions';
import { Bell, BellOff, Loader2 } from 'lucide-react';
import { cn } from '@/lib/utils';

interface SubscribeButtonProps {
  /** ID of the podcast to subscribe/unsubscribe */
  podcastId: number;
  /** Button variant (default: outline) */
  variant?: 'default' | 'outline' | 'ghost' | 'secondary';
  /** Button size (default: sm) */
  size?: 'default' | 'sm' | 'lg' | 'icon';
  /** Additional CSS classes */
  className?: string;
}

/**
 * Subscribe/Unsubscribe button for public podcasts
 *
 * Shows:
 * - "Subscribe" with bell icon when not subscribed
 * - "Subscribed" with bell-off icon when subscribed
 * - Loading spinner during mutation
 *
 * @example
 * <SubscribeButton podcastId={10} />
 * <SubscribeButton podcastId={10} variant="ghost" size="icon" />
 */
export function SubscribeButton({
  podcastId,
  variant = 'outline',
  size = 'sm',
  className,
}: SubscribeButtonProps) {
  const { data: subscriptions } = useSubscriptions(100, 0);
  const { mutate: subscribe, isPending: isSubscribing } = useSubscribe();
  const { mutate: unsubscribe, isPending: isUnsubscribing } = useUnsubscribe();

  // Check if user is subscribed to this podcast
  const isSubscribed = subscriptions?.subscriptions?.some(
    (sub) => sub.podcastId === podcastId
  ) ?? false;

  // Combined loading state
  const isPending = isSubscribing || isUnsubscribing;

  // Handle click - subscribe or unsubscribe
  const handleClick = (e: React.MouseEvent) => {
    // Prevent event bubbling (e.g., if button is inside a clickable card)
    e.preventDefault();
    e.stopPropagation();

    if (isSubscribed) {
      unsubscribe(podcastId);
    } else {
      subscribe(podcastId);
    }
  };

  return (
    <Button
      variant={isSubscribed ? 'secondary' : variant}
      size={size}
      onClick={handleClick}
      disabled={isPending}
      className={cn(className)}
      aria-label={isSubscribed ? 'Subscribed - click to unsubscribe' : 'Subscribe to podcast'}
    >
      {isPending ? (
        <Loader2 className="h-4 w-4 animate-spin" />
      ) : isSubscribed ? (
        <>
          <BellOff className="h-4 w-4 mr-2" />
          Subscribed
        </>
      ) : (
        <>
          <Bell className="h-4 w-4 mr-2" />
          Subscribe
        </>
      )}
    </Button>
  );
}
