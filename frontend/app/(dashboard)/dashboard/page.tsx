'use client';

import { useAuth } from '@/lib/hooks/useAuth';
import { useUserProfile } from '@/lib/hooks/useUserProfile';
import { DashboardHeader } from '@/components/dashboard/DashboardHeader';
import { NextScheduledPodcastCard } from '@/components/dashboard/NextScheduledPodcastCard';
import { UsageCard } from '@/components/dashboard/UsageCard';
import { RecentEpisodesSection } from '@/components/dashboard/RecentEpisodesSection';

export default function DashboardPage() {
  const { user } = useAuth();
  const { data: userProfile } = useUserProfile();

  // Convert user data to match DashboardHeader interface
  // Priority: user profile (from backend) > session name > email username
  const headerUser = {
    firstName: userProfile?.firstName || null,
    name: userProfile
      ? [userProfile.firstName, userProfile.lastName].filter(Boolean).join(' ') || null
      : user?.name || null,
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
