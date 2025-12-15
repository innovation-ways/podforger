/**
 * Library Page - Dashboard Route
 * F083: Public Library Subscriptions
 *
 * Spotify-inspired design with:
 * - Dynamic gradient hero with sound wave animation
 * - Glass-morphism tabs and cards
 * - Smooth staggered animations
 * - Refined dark mode aesthetic
 *
 * @route /dashboard/library
 */

'use client';

import { useState, Suspense, useEffect } from 'react';
import { useSearchParams, useRouter } from 'next/navigation';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Loader2, Library as LibraryIcon, Compass, Heart, Mic2, Radio } from 'lucide-react';
import { DiscoverTab } from '@/components/library/DiscoverTab';
import { SubscribedTab } from '@/components/library/SubscribedTab';
import { MyPodcastsTab } from '@/components/library/MyPodcastsTab';
import { BrowseTab } from '@/components/library/BrowseTab';
import { useUnreadCount } from '@/lib/hooks/useSubscriptions';
import { cn } from '@/lib/utils';

type TabValue = 'discover' | 'subscribed' | 'my-podcasts' | 'browse';

// Tab configuration with icons
const TABS = [
  { value: 'discover' as const, label: 'Discover', icon: Compass },
  { value: 'subscribed' as const, label: 'Subscribed', icon: Heart },
  { value: 'my-podcasts' as const, label: 'My Podcasts', icon: Mic2 },
  { value: 'browse' as const, label: 'Browse', icon: Radio },
];

function LibraryContent() {
  const searchParams = useSearchParams();
  const router = useRouter();

  // Get tab from URL or default to 'discover'
  const tabParam = searchParams.get('tab');
  const [activeTab, setActiveTab] = useState<TabValue>(
    (tabParam as TabValue) || 'discover'
  );

  // Get unread count for badge
  const { data: unreadData } = useUnreadCount();
  const unreadCount = unreadData?.unreadCount ?? 0;

  // Sync URL with tab state
  useEffect(() => {
    const url = new URL(window.location.href);
    const currentTab = url.searchParams.get('tab');
    if (currentTab !== activeTab) {
      setActiveTab((currentTab as TabValue) || 'discover');
    }
  }, [searchParams]);

  // Handle tab change
  const handleTabChange = (value: string) => {
    const newTab = value as TabValue;
    setActiveTab(newTab);

    const params = new URLSearchParams(searchParams);
    params.set('tab', newTab);
    router.push(`/dashboard/library?${params.toString()}`);
  };

  return (
    <div className="library-page animate-in fade-in duration-500">
      {/* Hero Header with Gradient */}
      <header className="relative overflow-hidden rounded-2xl mb-8">
        {/* Animated Gradient Background */}
        <div className="absolute inset-0 bg-gradient-to-br from-primary/30 via-primary/10 to-transparent" />
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,_var(--tw-gradient-stops))] from-emerald-500/20 via-transparent to-transparent" />

        {/* Subtle Sound Wave Pattern */}
        <div className="absolute inset-0 opacity-[0.03]" style={{
          backgroundImage: `url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cpath d='M30 10v40M20 15v30M40 15v30M10 20v20M50 20v20' stroke='%23fff' stroke-width='2' fill='none'/%3E%3C/svg%3E")`,
          backgroundSize: '60px 60px',
        }} />

        {/* Gradient Overlay for Depth */}
        <div className="absolute bottom-0 left-0 right-0 h-24 bg-gradient-to-t from-background to-transparent" />

        <div className="relative z-10 px-8 py-12">
          <div className="flex items-center gap-4 mb-4">
            <div className="p-3 rounded-xl bg-primary/20 backdrop-blur-sm">
              <LibraryIcon className="h-8 w-8 text-primary" />
            </div>
            <div>
              <p className="text-sm font-medium text-primary uppercase tracking-wider">
                Your Collection
              </p>
              <h1 className="text-3xl font-bold" style={{ fontFamily: 'var(--font-clash)' }}>
                Library
              </h1>
            </div>
          </div>
          <p className="text-muted-foreground max-w-xl">
            Discover new podcasts, follow your favorites, and never miss an episode from the shows you love.
          </p>
        </div>
      </header>

      {/* Main Content with Tabs */}
      <Tabs value={activeTab} onValueChange={handleTabChange} className="w-full">
        {/* Spotify-style Tab List - Green themed */}
        <TabsList className="h-auto p-1 bg-white/[0.02] backdrop-blur-sm border border-primary/20 rounded-xl mb-6 w-fit">
          {TABS.map((tab, index) => {
            const Icon = tab.icon;
            const isSubscribed = tab.value === 'subscribed';

            return (
              <TabsTrigger
                key={tab.value}
                value={tab.value}
                className={cn(
                  "relative px-4 py-2.5 rounded-lg transition-all duration-300",
                  "data-[state=active]:bg-primary data-[state=active]:text-primary-foreground",
                  "data-[state=active]:shadow-lg data-[state=active]:shadow-primary/30",
                  "data-[state=inactive]:text-muted-foreground",
                  "hover:text-foreground hover:bg-primary/10"
                )}
                style={{
                  animationDelay: `${index * 50}ms`,
                }}
              >
                <span className="flex items-center gap-2">
                  <Icon className="h-4 w-4" />
                  <span className="font-medium">{tab.label}</span>
                  {/* Notification Badge */}
                  {isSubscribed && unreadCount > 0 && (
                    <span className="ml-1 flex h-5 w-5 items-center justify-center rounded-full bg-red-500 text-[10px] font-bold text-white">
                      {unreadCount > 99 ? '99+' : unreadCount}
                    </span>
                  )}
                </span>
              </TabsTrigger>
            );
          })}
        </TabsList>

        {/* Discover Tab - Public podcasts to subscribe */}
        <TabsContent value="discover" className="mt-0 animate-in fade-in slide-in-from-bottom-2 duration-300">
          <DiscoverTab />
        </TabsContent>

        {/* Subscribed Tab - Feed from subscribed podcasts */}
        <TabsContent value="subscribed" className="mt-0 animate-in fade-in slide-in-from-bottom-2 duration-300">
          <SubscribedTab />
        </TabsContent>

        {/* My Podcasts Tab - Analytics for Pro users */}
        <TabsContent value="my-podcasts" className="mt-0 animate-in fade-in slide-in-from-bottom-2 duration-300">
          <MyPodcastsTab />
        </TabsContent>

        {/* Browse Tab - Podcast discovery */}
        <TabsContent value="browse" className="mt-0 animate-in fade-in slide-in-from-bottom-2 duration-300">
          <BrowseTab />
        </TabsContent>
      </Tabs>
    </div>
  );
}

export default function LibraryPage() {
  return (
    <Suspense fallback={
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="w-8 h-8 animate-spin text-primary" />
          <p className="text-sm text-muted-foreground">Loading library...</p>
        </div>
      </div>
    }>
      <LibraryContent />
    </Suspense>
  );
}
