'use client';

import { useAuth } from '@/lib/hooks/useAuth';
import { DashboardHeader } from '@/components/dashboard/DashboardHeader';
import { NextScheduledPodcastCard } from '@/components/dashboard/NextScheduledPodcastCard';
import { UsageCard } from '@/components/dashboard/UsageCard';
import { RecentEpisodesSection } from '@/components/dashboard/RecentEpisodesSection';

export default function DashboardPage() {
  const { user } = useAuth();

  // Convert user data to match DashboardHeader interface
  const headerUser = {
    name: user ? [user.first_name, user.last_name].filter(Boolean).join(' ') || null : null,
    email: user?.email || '',
  };

  return (
    <div className="p-8" data-testid="dashboard-page">
      <DashboardHeader user={headerUser} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-8">
        <NextScheduledPodcastCard />
        <UsageCard />
      </div>

      <RecentEpisodesSection className="mt-8" />
    </div>
  );
}
