'use client';

import { useState, useEffect } from 'react';
import { usePathname } from 'next/navigation';
import Link from 'next/link';
import Image from 'next/image';
import { User as UserIcon, Settings, CreditCard, BarChart3, ChevronLeft } from 'lucide-react';
import { cn } from '@/lib/utils';
import { useAuth } from '@/lib/hooks/useAuth';
import { useAvatarInfo } from '@/lib/hooks/useUserProfile';

interface SettingsLayoutProps {
  children: React.ReactNode;
}

const SETTINGS_TABS = [
  {
    href: '/dashboard/settings',
    label: 'Account',
    icon: Settings,
    exact: true,
  },
  {
    href: '/dashboard/settings/billing',
    label: 'Billing',
    icon: CreditCard,
    exact: false,
  },
  {
    href: '/dashboard/settings/usage',
    label: 'Usage',
    icon: BarChart3,
    exact: false,
  },
];

export default function SettingsLayout({ children }: SettingsLayoutProps) {
  const pathname = usePathname();
  const { user } = useAuth();
  const { data: avatarInfo } = useAvatarInfo();
  const [avatarBlobUrl, setAvatarBlobUrl] = useState<string | null>(null);

  // Fetch avatar as blob with authentication (required because avatar endpoint needs auth)
  useEffect(() => {
    let isMounted = true;
    let blobUrl: string | null = null;

    // F070: Authentication is handled via httpOnly session cookies
    async function fetchAvatarBlob() {
      if (!avatarInfo?.has_avatar || !avatarInfo.avatar_url) {
        if (blobUrl) {
          URL.revokeObjectURL(blobUrl);
        }
        setAvatarBlobUrl(null);
        return;
      }

      try {
        const backendUrl = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';
        const url = `${backendUrl}${avatarInfo.avatar_url}?t=${avatarInfo.avatar_updated_date || ''}`;

        // Authentication is handled via httpOnly session cookie (F070)
        const response = await fetch(url, {
          credentials: 'include', // Send httpOnly session cookie
        });

        if (!response.ok) {
          return;
        }

        const blob = await response.blob();

        if (isMounted) {
          blobUrl = URL.createObjectURL(blob);
          setAvatarBlobUrl(blobUrl);
        }
      } catch (error) {
        console.error('[Settings Layout Avatar] Error fetching avatar:', error);
      }
    }

    fetchAvatarBlob();

    // Cleanup: revoke blob URL when component unmounts or avatar changes
    return () => {
      isMounted = false;
      if (blobUrl) {
        URL.revokeObjectURL(blobUrl);
      }
    };
  }, [avatarInfo?.has_avatar, avatarInfo?.avatar_url, avatarInfo?.avatar_updated_date]);

  const displayName = user?.firstName
    ? `${user.firstName}${user.lastName ? ` ${user.lastName}` : ''}`
    : user?.email?.split('@')[0] || 'User';

  return (
    <div className="min-h-screen bg-background">
      {/* Settings Header - Spotify-inspired */}
      <div className="sticky top-0 z-10 bg-background/95 backdrop-blur-sm border-b border-border/50">
        <div className="max-w-4xl mx-auto px-6 py-6">
          {/* Back navigation */}
          <Link
            href="/dashboard/podcasts"
            className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground transition-colors mb-6 group"
          >
            <ChevronLeft className="w-4 h-4 transition-transform group-hover:-translate-x-1" />
            Back to Podcasts
          </Link>

          {/* User Profile Header */}
          <div className="flex items-center gap-5 mb-8">
            {/* Large Avatar */}
            <div className="relative w-20 h-20 rounded-full overflow-hidden bg-card border-2 border-border/50 flex items-center justify-center shadow-lg">
              {avatarBlobUrl ? (
                <Image
                  src={avatarBlobUrl}
                  alt={displayName}
                  fill
                  className="object-cover"
                  unoptimized={true}
                />
              ) : (
                <UserIcon className="w-10 h-10 text-muted-foreground" />
              )}
            </div>

            {/* User Info */}
            <div>
              <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1">
                Profile
              </p>
              <h1
                className="text-3xl font-bold tracking-tight"
                style={{ fontFamily: 'var(--font-clash)' }}
              >
                {displayName}
              </h1>
              <p className="text-sm text-muted-foreground mt-1">
                {user?.email}
              </p>
            </div>
          </div>

          {/* Tab Navigation - Spotify style */}
          <nav className="flex gap-1" role="tablist">
            {SETTINGS_TABS.map((tab) => {
              const isActive = tab.exact
                ? pathname === tab.href
                : pathname.startsWith(tab.href);
              const Icon = tab.icon;

              return (
                <Link
                  key={tab.href}
                  href={tab.href}
                  role="tab"
                  aria-selected={isActive}
                  className={cn(
                    'relative flex items-center gap-2 px-5 py-3 rounded-full text-sm font-medium transition-all duration-200',
                    isActive
                      ? 'bg-card text-foreground shadow-sm'
                      : 'text-muted-foreground hover:text-foreground hover:bg-card/50'
                  )}
                >
                  <Icon className="w-4 h-4" />
                  {tab.label}

                  {/* Active indicator dot */}
                  {isActive && (
                    <span className="absolute -bottom-0.5 left-1/2 -translate-x-1/2 w-1 h-1 rounded-full bg-primary" />
                  )}
                </Link>
              );
            })}
          </nav>
        </div>
      </div>

      {/* Content Area */}
      <div className="max-w-4xl mx-auto">
        {children}
      </div>
    </div>
  );
}
