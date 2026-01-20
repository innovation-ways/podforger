'use client';

/**
 * Account Settings Page - Sonic Noir Design
 *
 * Streamlined settings management with dark premium aesthetic
 * matching the Spotify-inspired design system.
 *
 * Updated: 2025-12-15 - Button styling improvements
 */

import { useState, useEffect, useRef, useMemo } from 'react';
import { useTheme } from 'next-themes';
import { useAuth } from '@/lib/hooks/useAuth';
import { useUserProfile, useUpdateUserProfile } from '@/lib/hooks/useUserProfile';
import { useUserPreferences, useUpdateUserPreferences } from '@/lib/hooks/useUserProfile';
import { useUploadAvatar, useDeleteAvatar, useAvatarInfo } from '@/lib/hooks/useUserProfile';
import { useUserTier } from '@/lib/hooks/useUserTier';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue, SelectSeparator } from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import { Skeleton } from '@/components/ui/skeleton';
import { toast } from 'sonner';
import {
  Loader2,
  Upload,
  X,
  User as UserIcon,
  KeyRound,
  Mail,
  Globe,
  Clock,
  Bell,
  Shield,
  Sun,
  Moon,
  Monitor,
  Camera,
  Check,
} from 'lucide-react';
import { changePassword } from '@/lib/api/userProfile';
import Image from 'next/image';
import { getOrderedCountries, getTimezonesForCountry, TOP_COUNTRIES, getCountryByCode } from '@/lib/data/countries';
import { ChangePasswordDialog } from '@/components/settings/ChangePasswordDialog';
import { DeleteAccountSection } from '@/components/settings/DeleteAccountSection';
import { useRouter } from 'next/navigation';
import { cn } from '@/lib/utils';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';

// Language list (ISO 639-1)
const LANGUAGES = [
  { code: 'en', name: 'English' },
  { code: 'es', name: 'Spanish' },
  { code: 'fr', name: 'French' },
  { code: 'de', name: 'German' },
  { code: 'it', name: 'Italian' },
  { code: 'ja', name: 'Japanese' },
  { code: 'zh', name: 'Chinese' },
];

/**
 * SettingsCard - Reusable card component for settings sections
 */
function SettingsCard({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "rounded-xl border border-primary/20 bg-white/[0.02]",
        "transition-all duration-300",
        "hover:border-primary/30",
        "dark:hover:shadow-[0_0_30px_rgba(29,185,84,0.05)]",
        className
      )}
    >
      {children}
    </div>
  );
}

/**
 * SectionHeader - Consistent header for settings sections
 */
function SectionHeader({
  icon: Icon,
  title,
  description,
}: {
  icon: React.ElementType;
  title: string;
  description?: string;
}) {
  return (
    <div className="flex items-start gap-3 mb-5">
      <div className="p-2 rounded-lg bg-primary/10 text-primary">
        <Icon className="w-4 h-4" />
      </div>
      <div>
        <h2 className="text-base font-semibold tracking-tight">{title}</h2>
        {description && (
          <p className="text-sm text-muted-foreground mt-0.5">{description}</p>
        )}
      </div>
    </div>
  );
}

/**
 * NotificationRow - Toggle row for notifications
 * Updated for F097 to support Pro feature gating
 */
function NotificationRow({
  id,
  label,
  description,
  checked,
  onCheckedChange,
  disabled,
  testId,
  proFeature,
}: {
  id: string;
  label: string;
  description: string;
  checked: boolean;
  onCheckedChange: (checked: boolean) => void;
  disabled?: boolean;
  testId?: string;
  proFeature?: boolean;
}) {
  return (
    <div
      className={cn(
        "flex items-center justify-between py-3 border-b border-white/[0.04] last:border-0",
        proFeature && "opacity-60"
      )}
      data-testid={testId}
    >
      <div className="space-y-0.5 pr-4">
        <div className="flex items-center gap-2">
          <Label
            htmlFor={id}
            className={cn(
              "text-sm font-medium",
              proFeature ? "cursor-not-allowed" : "cursor-pointer"
            )}
          >
            {label}
          </Label>
          {proFeature && (
            <span className="px-1.5 py-0.5 text-[10px] font-medium rounded bg-primary/20 text-primary">
              PRO
            </span>
          )}
        </div>
        <p className="text-xs text-muted-foreground">{description}</p>
      </div>
      <Switch
        id={id}
        checked={checked}
        onCheckedChange={onCheckedChange}
        disabled={disabled}
        className={cn(
          "data-[state=checked]:bg-primary data-[state=unchecked]:bg-white/[0.1]",
          "data-[state=unchecked]:border data-[state=unchecked]:border-primary/30",
          proFeature && "cursor-not-allowed"
        )}
        data-testid={testId ? `${testId}-switch` : undefined}
      />
    </div>
  );
}

/**
 * ThemeOption - Visual theme selector button
 */
function ThemeOption({
  label,
  icon: Icon,
  isSelected,
  onClick,
  testId,
}: {
  label: string;
  icon: React.ElementType;
  isSelected: boolean;
  onClick: () => void;
  testId?: string;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      data-testid={testId}
      className={cn(
        "relative flex flex-col items-center gap-2 p-4 rounded-xl border transition-all duration-200",
        isSelected
          ? "border-primary bg-primary/10 text-foreground"
          : "border-primary/20 bg-white/[0.02] text-muted-foreground hover:border-primary/40 hover:bg-white/[0.04]"
      )}
    >
      <Icon className={cn("w-5 h-5", isSelected && "text-primary")} />
      <span className="text-xs font-medium">{label}</span>
      {isSelected && (
        <div className="absolute top-2 right-2">
          <Check className="w-3 h-3 text-primary" />
        </div>
      )}
    </button>
  );
}

export default function SettingsPage() {
  const router = useRouter();
  const { setTheme } = useTheme();
  const { user, isLoading: userLoading } = useAuth();
  const { data: profile, isLoading: profileLoading } = useUserProfile();
  const { data: preferences, isLoading: preferencesLoading } = useUserPreferences();
  const { isFree, isLoading: tierLoading } = useUserTier();

  // DEBUG: Log preferences to find the issue
  console.log('DEBUG preferences:', { preferences, preferencesLoading, emailOnEpisodeComplete: preferences?.emailOnEpisodeComplete });

  const { data: avatarInfo } = useAvatarInfo();
  const updateProfile = useUpdateUserProfile();
  const updatePreferences = useUpdateUserPreferences();
  const uploadAvatar = useUploadAvatar();
  const deleteAvatar = useDeleteAvatar();

  const fileInputRef = useRef<HTMLInputElement>(null);

  const [formData, setFormData] = useState({
    email: '',
    first_name: '',
    last_name: '',
    timezone: 'UTC',
    country: '',
    preferred_language: 'en',
    theme: 'system' as 'light' | 'dark' | 'system',
  });

  const [avatarPreview, setAvatarPreview] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isPasswordDialogOpen, setIsPasswordDialogOpen] = useState(false);
  const [isPasswordChanging, setIsPasswordChanging] = useState(false);
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);
  const [changedFields, setChangedFields] = useState<string[]>([]);
  const [showUnsavedDialog, setShowUnsavedDialog] = useState(false);
  const [pendingAction, setPendingAction] = useState<'cancel' | 'navigate' | null>(null);
  const [pendingNavigationUrl, setPendingNavigationUrl] = useState<string | null>(null);
  const [avatarError, setAvatarError] = useState(false);
  const [avatarBlobUrl, setAvatarBlobUrl] = useState<string | null>(null);

  // Compute available timezones based on the current country selection
  // Priority: formData.country (user edited) > profile.country (from server) > null
  const effectiveCountry = formData.country || profile?.country || null;
  const availableTimezones = useMemo(() => {
    return getTimezonesForCountry(effectiveCountry);
  }, [effectiveCountry]);

  // Compute effective timezone value for the Select
  // Priority: formData.timezone (if valid in current options) > profile.timezone (initial load)
  const effectiveTimezone = useMemo(() => {
    // Check if formData.timezone is valid in current available options
    const formTimezoneValid = availableTimezones.some(tz => tz.value === formData.timezone);
    if (formTimezoneValid) {
      return formData.timezone;
    }
    // Fall back to profile timezone if valid
    if (profile?.timezone) {
      const profileTimezoneValid = availableTimezones.some(tz => tz.value === profile.timezone);
      if (profileTimezoneValid) {
        return profile.timezone;
      }
    }
    // Return empty string to show placeholder
    return '';
  }, [formData.timezone, profile?.timezone, availableTimezones]);

  // Initialize form data when profile and preferences are loaded
  useEffect(() => {
    if (profile) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- Intentional: initialize form from server data
      setFormData((prev) => ({
        ...prev,
        email: profile.email || '',
        first_name: profile.firstName || '',
        last_name: profile.lastName || '',
        timezone: profile.timezone || 'UTC',
        country: profile.country || '',
        preferred_language: profile.preferredLanguage || 'en',
        theme: (preferences?.theme as 'light' | 'dark' | 'system') || 'system',
      }));
    }
  }, [profile, preferences]);

  // Detect unsaved changes
  // Use effective values for timezone and country to avoid false positives during initial load
  useEffect(() => {
    if (!profile || !preferences) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- Intentional: derived state sync
      setHasUnsavedChanges(false);
      setChangedFields([]);
      return;
    }

    // Track which fields have differences for debugging
    const diffs: string[] = [];

    if (formData.email !== (profile.email || '')) diffs.push('email');
    if (formData.first_name !== (profile.firstName || '')) diffs.push('firstName');
    if (formData.last_name !== (profile.lastName || '')) diffs.push('lastName');
    if ((effectiveTimezone || 'UTC') !== (profile.timezone || 'UTC')) diffs.push('timezone');
    if ((effectiveCountry || '') !== (profile.country || '')) diffs.push('country');
    if (formData.preferred_language !== (profile.preferredLanguage || 'en')) diffs.push('language');
    if ((formData.theme || 'system') !== (preferences?.theme || 'system')) diffs.push('theme');

    // Debug logging - use a simple format that's easier to match in tests
    if (diffs.length > 0) {
      console.log(`DEBUG_CHANGES: ${diffs.join(',')}`);
    }

    setHasUnsavedChanges(diffs.length > 0);
    setChangedFields(diffs);
  }, [formData, profile, preferences, effectiveTimezone, effectiveCountry]);

  // Browser unload warning
  useEffect(() => {
    const handleBeforeUnload = (e: BeforeUnloadEvent) => {
      if (hasUnsavedChanges) {
        e.preventDefault();
        e.returnValue = '';
      }
    };

    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => window.removeEventListener('beforeunload', handleBeforeUnload);
  }, [hasUnsavedChanges]);

  // Block client-side navigation
  useEffect(() => {
    const handleLinkClick = (e: MouseEvent) => {
      if (!hasUnsavedChanges) return;

      const target = e.target as HTMLElement;
      const link = target.closest('a[href]') as HTMLAnchorElement | null;

      if (link && link.href && !link.href.includes('#') && link.href.startsWith(window.location.origin)) {
        e.preventDefault();
        e.stopPropagation();

        const url = new URL(link.href);
        setPendingNavigationUrl(url.pathname);
        setPendingAction('navigate');
        setShowUnsavedDialog(true);
      }
    };

    document.addEventListener('click', handleLinkClick, true);
    return () => document.removeEventListener('click', handleLinkClick, true);
  }, [hasUnsavedChanges]);

  // Reset avatar error when URL changes
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- Intentional: reset error on data change
    setAvatarError(false);
  }, [avatarInfo?.avatar_url, avatarInfo?.avatar_updated_date]);

  // Fetch avatar as blob with authentication
  useEffect(() => {
    let isMounted = true;
    let blobUrl: string | null = null;

    async function fetchAvatarBlob() {
      if (!avatarInfo?.has_avatar || !avatarInfo.avatar_url) {
        if (blobUrl) {
          URL.revokeObjectURL(blobUrl);
        }
        setAvatarBlobUrl(null);
        return;
      }

      try {
        // Get access token from NextAuth session
        const sessionResponse = await fetch('/api/auth/session');
        const session = sessionResponse.ok ? await sessionResponse.json() : null;
        const accessToken = session?.accessToken;

        const backendUrl = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';
        const url = `${backendUrl}${avatarInfo.avatar_url}?t=${avatarInfo.avatar_updated_date || ''}`;

        const headers: Record<string, string> = {};
        if (accessToken) {
          headers['Authorization'] = `Bearer ${accessToken}`;
        }

        const response = await fetch(url, {
          credentials: 'include',
          headers,
        });

        if (!response.ok) {
          setAvatarError(true);
          return;
        }

        const blob = await response.blob();

        if (isMounted) {
          blobUrl = URL.createObjectURL(blob);
          setAvatarBlobUrl(blobUrl);
        }
      } catch {
        if (isMounted) {
          setAvatarError(true);
        }
      }
    }

    fetchAvatarBlob();

    return () => {
      isMounted = false;
      if (blobUrl) {
        URL.revokeObjectURL(blobUrl);
      }
    };
  }, [avatarInfo?.has_avatar, avatarInfo?.avatar_url, avatarInfo?.avatar_updated_date]);

  const backendUrl = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';
  const currentAvatarUrl = avatarInfo?.has_avatar && avatarInfo.avatar_url
    ? `${backendUrl}${avatarInfo.avatar_url}?t=${avatarInfo.avatar_updated_date || ''}`
    : null;

  const handleCountryChange = (countryCode: string) => {
    // Get timezones for the new country to check if current timezone is valid
    const timezones = getTimezonesForCountry(countryCode);
    const currentTimezoneValid = timezones.some(tz => tz.value === formData.timezone);

    // Update country and reset timezone if not valid for new country
    if (!currentTimezoneValid && timezones.length > 0) {
      setFormData({ ...formData, country: countryCode, timezone: timezones[0].value });
    } else {
      setFormData({ ...formData, country: countryCode });
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    try {
      const updates: Record<string, string | null> = {};
      const preferenceUpdates: Record<string, string> = {};

      if (formData.email !== profile?.email) {
        updates.email = formData.email;
      }

      if (formData.first_name !== (profile?.firstName || '')) {
        updates.first_name = formData.first_name;
      }

      if (formData.last_name !== (profile?.lastName || '')) {
        updates.last_name = formData.last_name;
      }

      // Use effective values for timezone and country since the UI displays effective values
      if (effectiveTimezone !== (profile?.timezone || 'UTC')) {
        updates.timezone = effectiveTimezone;
      }

      if (effectiveCountry !== (profile?.country || '')) {
        updates.country = effectiveCountry || null;
      }

      if (formData.preferred_language !== profile?.preferredLanguage) {
        updates.preferred_language = formData.preferred_language;
      }

      if (formData.theme !== preferences?.theme) {
        preferenceUpdates.theme = formData.theme;
      }

      if (Object.keys(updates).length === 0 && Object.keys(preferenceUpdates).length === 0) {
        toast.info('No changes to save');
        return;
      }

      if (Object.keys(updates).length > 0) {
        await updateProfile.mutateAsync(updates);
      }

      if (Object.keys(preferenceUpdates).length > 0) {
        await updatePreferences.mutateAsync(preferenceUpdates);
      }

      toast.success('Settings updated successfully');
      setHasUnsavedChanges(false);
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : 'Failed to update settings'
      );
    }
  };

  const handleCancelClick = () => {
    if (hasUnsavedChanges) {
      setPendingAction('cancel');
      setShowUnsavedDialog(true);
    } else {
      handleCancelAction();
    }
  };

  const handleCancelAction = () => {
    if (profile) {
      const newCountry = profile.country || '';
      const originalTheme = (preferences?.theme as 'light' | 'dark' | 'system') || 'system';

      setFormData({
        email: profile.email || '',
        first_name: profile.firstName || '',
        last_name: profile.lastName || '',
        timezone: profile.timezone || 'UTC',
        country: newCountry,
        preferred_language: profile.preferredLanguage || 'en',
        theme: originalTheme,
      });

      setTheme(originalTheme);

      document.documentElement.classList.remove('light', 'dark');
      if (originalTheme !== 'system') {
        document.documentElement.classList.add(originalTheme);
        document.documentElement.style.colorScheme = originalTheme;
      } else {
        const systemTheme = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
        document.documentElement.classList.add(systemTheme);
        document.documentElement.style.colorScheme = systemTheme;
      }
      localStorage.setItem('theme', originalTheme);

      // Note: availableTimezones is computed via useMemo from formData.country,
      // so it will automatically update when we reset formData above
      setHasUnsavedChanges(false);
      toast.info('Changes discarded');
    }
  };

  const handleUnsavedDialogAction = async (action: 'save' | 'discard') => {
    if (action === 'save') {
      await handleSubmit(new Event('submit') as unknown as React.FormEvent);

      if (pendingAction === 'navigate' && pendingNavigationUrl) {
        router.push(pendingNavigationUrl);
      }
    } else if (action === 'discard') {
      if (pendingAction === 'cancel') {
        handleCancelAction();
      } else if (pendingAction === 'navigate' && pendingNavigationUrl) {
        router.push(pendingNavigationUrl);
      }
    }
    setShowUnsavedDialog(false);
    setPendingAction(null);
    setPendingNavigationUrl(null);
  };

  const handlePasswordChange = async (currentPassword: string, newPassword: string) => {
    setIsPasswordChanging(true);
    try {
      await changePassword(currentPassword, newPassword);
    } finally {
      setIsPasswordChanging(false);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!file.type.startsWith('image/')) {
      toast.error('Please select an image file');
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      toast.error('Image must be less than 5MB');
      return;
    }

    setSelectedFile(file);

    const reader = new FileReader();
    reader.onload = (e) => {
      setAvatarPreview(e.target?.result as string);
    };
    reader.readAsDataURL(file);
  };

  const handleAvatarUpload = async () => {
    if (!selectedFile) return;

    try {
      await uploadAvatar.mutateAsync(selectedFile);
      toast.success('Avatar uploaded successfully');
      setSelectedFile(null);
      setAvatarPreview(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to upload avatar');
    }
  };

  const handleAvatarDelete = async () => {
    try {
      await deleteAvatar.mutateAsync();
      toast.success('Avatar deleted successfully');
      setAvatarPreview(null);
      setSelectedFile(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to delete avatar');
    }
  };

  const handleThemeChange = (newTheme: 'light' | 'dark' | 'system') => {
    setFormData({ ...formData, theme: newTheme });
    setTheme(newTheme);

    document.documentElement.classList.remove('light', 'dark');

    if (newTheme !== 'system') {
      document.documentElement.classList.add(newTheme);
      document.documentElement.style.colorScheme = newTheme;
    } else {
      const systemTheme = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
      document.documentElement.classList.add(systemTheme);
      document.documentElement.style.colorScheme = systemTheme;
    }

    localStorage.setItem('theme', newTheme);
  };

  const handleNotificationToggle = async (key: string, value: boolean) => {
    try {
      // Convert camelCase to snake_case for API compatibility
      // e.g., emailOnEpisodeComplete -> email_on_episode_complete
      const snakeCaseKey = key.replace(/([A-Z])/g, '_$1').toLowerCase();
      console.log('Sending preference update:', { key, snakeCaseKey, value, payload: { [snakeCaseKey]: value } });
      await updatePreferences.mutateAsync({ [snakeCaseKey]: value });
      toast.success('Notification preferences updated');
    } catch (err) {
      console.error('Preference update error:', err);
      toast.error('Failed to update notification preferences');
    }
  };

  const isLoading = userLoading || profileLoading || preferencesLoading || tierLoading;

  if (isLoading) {
    return <SettingsPageSkeleton />;
  }

  return (
    <div className="p-6 md:p-8 space-y-6" data-testid="settings-page">
      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Profile Picture Section */}
        <SettingsCard className="p-6">
          <SectionHeader
            icon={Camera}
            title="Profile Picture"
            description="Upload a photo to personalize your account"
          />

          <div className="flex items-center gap-6">
            {/* Avatar Display */}
            <div className="relative group">
              <div className="relative w-24 h-24 rounded-full overflow-hidden bg-white/[0.05] border-2 border-white/[0.08] flex items-center justify-center">
                {(avatarPreview || avatarBlobUrl) && !avatarError ? (
                  <Image
                    src={avatarPreview || avatarBlobUrl || ''}
                    alt="Profile avatar"
                    fill
                    className="object-cover"
                    unoptimized={true}
                    onError={() => setAvatarError(true)}
                  />
                ) : (
                  <UserIcon className="w-10 h-10 text-muted-foreground" />
                )}
              </div>

              {/* Hover overlay */}
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                aria-label="Change profile picture"
                className="absolute inset-0 rounded-full bg-black/60 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center"
              >
                <Camera className="w-6 h-6 text-white" />
              </button>
            </div>

            {/* Avatar Actions */}
            <div className="flex-1 space-y-3">
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                onChange={handleFileChange}
                className="hidden"
              />

              {selectedFile ? (
                <div className="flex gap-2">
                  <Button
                    type="button"
                    onClick={handleAvatarUpload}
                    disabled={uploadAvatar.isPending}
                    size="sm"
                    className="bg-primary hover:bg-primary/90"
                  >
                    {uploadAvatar.isPending ? (
                      <>
                        <Loader2 className="w-3.5 h-3.5 mr-2 animate-spin" />
                        Uploading...
                      </>
                    ) : (
                      <>
                        <Upload className="w-3.5 h-3.5 mr-2" />
                        Upload
                      </>
                    )}
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    onClick={() => {
                      setSelectedFile(null);
                      setAvatarPreview(null);
                      if (fileInputRef.current) {
                        fileInputRef.current.value = '';
                      }
                    }}
                    size="sm"
                  >
                    Cancel
                  </Button>
                </div>
              ) : (
                <div className="flex gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => fileInputRef.current?.click()}
                    size="sm"
                    className="border-primary/30 hover:border-primary/50 hover:bg-primary/10"
                  >
                    Choose Photo
                  </Button>
                  {currentAvatarUrl && (
                    <Button
                      type="button"
                      variant="ghost"
                      onClick={handleAvatarDelete}
                      disabled={deleteAvatar.isPending}
                      size="sm"
                      className="text-red-400 hover:text-red-300 hover:bg-red-500/10"
                    >
                      {deleteAvatar.isPending ? (
                        <>
                          <Loader2 className="w-3.5 h-3.5 mr-2 animate-spin" />
                          Removing...
                        </>
                      ) : (
                        <>
                          <X className="w-3.5 h-3.5 mr-2" />
                          Remove
                        </>
                      )}
                    </Button>
                  )}
                </div>
              )}
              <p className="text-xs text-muted-foreground">
                JPG, PNG or WebP. Max 5MB.
              </p>
            </div>
          </div>
        </SettingsCard>

        {/* Account Information Section */}
        <SettingsCard className="p-6">
          <SectionHeader
            icon={Mail}
            title="Account Information"
            description="Manage your personal details"
          />

          <div className="space-y-5">
            <div>
              <Label htmlFor="email" className="text-sm text-muted-foreground">
                Email Address
              </Label>
              <Input
                id="email"
                type="email"
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                placeholder="your.email@example.com"
                required
                data-testid="settings-email-input"
                className="mt-1.5 bg-white/[0.03] border-primary/20 focus:border-primary/50"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <Label htmlFor="first_name" className="text-sm text-muted-foreground">
                  First Name
                </Label>
                <Input
                  id="first_name"
                  type="text"
                  value={formData.first_name}
                  onChange={(e) => setFormData({ ...formData, first_name: e.target.value })}
                  data-testid="settings-firstname-input"
                  className="mt-1.5 bg-white/[0.03] border-primary/20 focus:border-primary/50"
                />
              </div>

              <div>
                <Label htmlFor="last_name" className="text-sm text-muted-foreground">
                  Last Name
                </Label>
                <Input
                  id="last_name"
                  type="text"
                  value={formData.last_name}
                  onChange={(e) => setFormData({ ...formData, last_name: e.target.value })}
                  data-testid="settings-lastname-input"
                  className="mt-1.5 bg-white/[0.03] border-primary/20 focus:border-primary/50"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <Label htmlFor="country" className="text-sm text-muted-foreground flex items-center gap-1.5">
                  <Globe className="w-3.5 h-3.5" />
                  Country
                </Label>
                {/* Key forces remount when profile loads to ensure Select displays correct initial value */}
                <Select
                  key={`country-${profile?.country || 'init'}`}
                  value={effectiveCountry || ''}
                  onValueChange={handleCountryChange}
                >
                  <SelectTrigger
                    id="country"
                    data-testid="settings-country-select"
                    className="mt-1.5 bg-white/[0.03] border-primary/20 focus:border-primary/50"
                  >
                    <SelectValue placeholder="Select country">
                      {effectiveCountry && getCountryByCode(effectiveCountry) ? (
                        <span className="flex items-center gap-2">
                          <span>{getCountryByCode(effectiveCountry)?.flag}</span>
                          <span>{getCountryByCode(effectiveCountry)?.name}</span>
                        </span>
                      ) : (
                        'Select country'
                      )}
                    </SelectValue>
                  </SelectTrigger>
                  <SelectContent>
                    {TOP_COUNTRIES.map((country) => (
                      <SelectItem key={country.code} value={country.code}>
                        <span className="flex items-center gap-2">
                          <span>{country.flag}</span>
                          <span>{country.name}</span>
                        </span>
                      </SelectItem>
                    ))}
                    <SelectSeparator />
                    {getOrderedCountries()
                      .filter(c => !TOP_COUNTRIES.some(tc => tc.code === c.code))
                      .map((country) => (
                        <SelectItem key={country.code} value={country.code}>
                          <span className="flex items-center gap-2">
                            <span>{country.flag}</span>
                            <span>{country.name}</span>
                          </span>
                        </SelectItem>
                      ))}
                  </SelectContent>
                </Select>
              </div>

              <div>
                <Label htmlFor="preferred_language" className="text-sm text-muted-foreground">
                  Language
                </Label>
                <Select
                  value={formData.preferred_language}
                  onValueChange={(value) => setFormData({ ...formData, preferred_language: value })}
                >
                  <SelectTrigger
                    id="preferred_language"
                    data-testid="settings-language-select"
                    className="mt-1.5 bg-white/[0.03] border-primary/20 focus:border-primary/50"
                  >
                    <SelectValue placeholder="Select language" />
                  </SelectTrigger>
                  <SelectContent>
                    {LANGUAGES.map((lang) => (
                      <SelectItem key={lang.code} value={lang.code}>
                        {lang.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div>
              <Label htmlFor="timezone" className="text-sm text-muted-foreground flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5" />
                Timezone <span className="text-primary">*</span>
              </Label>
              {/* Key forces remount when profile loads to ensure Select displays correct initial value */}
              <Select
                key={`tz-${profile?.timezone || 'init'}-${effectiveCountry || 'none'}`}
                value={effectiveTimezone}
                onValueChange={(value) => setFormData({ ...formData, timezone: value })}
              >
                <SelectTrigger
                  id="timezone"
                  data-testid="settings-timezone-select"
                  data-effective-timezone={effectiveTimezone}
                  data-effective-country={effectiveCountry}
                  className="mt-1.5 bg-white/[0.03] border-primary/20 focus:border-primary/50"
                >
                  <SelectValue placeholder="Select timezone" />
                </SelectTrigger>
                <SelectContent>
                  {availableTimezones.map((tz) => (
                    <SelectItem key={tz.value} value={tz.value}>
                      {tz.label} ({tz.offset})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-xs text-muted-foreground mt-1.5">
                Used for scheduling podcast episodes
              </p>
            </div>

            {/* Account Status */}
            <div className="pt-4 border-t border-white/[0.06]">
              <div className="flex flex-wrap gap-6 text-sm">
                <div className="flex items-center gap-2">
                  <span className="text-muted-foreground">Status:</span>
                  {user?.isActive ? (
                    <span className="inline-flex items-center gap-1 text-primary">
                      <span className="w-1.5 h-1.5 rounded-full bg-primary" />
                      Active
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-red-400">
                      <span className="w-1.5 h-1.5 rounded-full bg-red-400" />
                      Inactive
                    </span>
                  )}
                </div>
                {user?.isSuperuser && (
                  <div className="flex items-center gap-2">
                    <span className="text-muted-foreground">Role:</span>
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-primary/20 text-primary">
                      Admin
                    </span>
                  </div>
                )}
              </div>
            </div>
          </div>
        </SettingsCard>

        {/* Appearance Section */}
        <SettingsCard className="p-6">
          <SectionHeader
            icon={Sun}
            title="Appearance"
            description="Customize how PodForger looks"
          />

          <div className="grid grid-cols-3 gap-3">
            <ThemeOption
              label="Light"
              icon={Sun}
              isSelected={formData.theme === 'light'}
              onClick={() => handleThemeChange('light')}
              testId="theme-light-button"
            />
            <ThemeOption
              label="Dark"
              icon={Moon}
              isSelected={formData.theme === 'dark'}
              onClick={() => handleThemeChange('dark')}
              testId="theme-dark-button"
            />
            <ThemeOption
              label="System"
              icon={Monitor}
              isSelected={formData.theme === 'system'}
              onClick={() => handleThemeChange('system')}
              testId="theme-system-button"
            />
          </div>
        </SettingsCard>

        {/* Notifications Section */}
        <SettingsCard className="p-6">
          <SectionHeader
            icon={Bell}
            title="Notifications"
            description="Choose what you want to be notified about"
          />

          <div className="space-y-1">
            {/* Episode Complete - Email (Pro Feature) */}
            <NotificationRow
              id="emailOnEpisodeComplete"
              label="Episode Complete"
              description={
                isFree
                  ? "Upgrade to Pro to receive email notifications"
                  : "Email when an episode finishes generating"
              }
              checked={!isFree && (preferences?.emailOnEpisodeComplete ?? true)}
              onCheckedChange={(checked) => handleNotificationToggle('emailOnEpisodeComplete', checked)}
              disabled={updatePreferences.isPending || isFree}
              testId="notification-episode-complete"
              proFeature={isFree}
            />

{/*             Episode Error - Email (Pro Feature)
            <NotificationRow
              id="emailOnEpisodeError"
              label="Episode Error"
              description={
                isFree
                  ? "Upgrade to Pro to receive email notifications"
                  : "Email when an episode generation fails"
              }
              checked={!isFree && (preferences?.emailOnEpisodeError ?? true)}
              onCheckedChange={(checked) => handleNotificationToggle('emailOnEpisodeError', checked)}
              disabled={updatePreferences.isPending || isFree}
              testId="notification-episode-error"
              proFeature={isFree}
            /> */}

            {/* Podcast Invite - Email (Pro Feature) */}
           {/*  <NotificationRow
              id="emailOnPodcastInvite"
              label="Podcast Invite"
              description={
                isFree
                  ? "Upgrade to Pro to receive email notifications"
                  : "Email when someone invites you to a podcast"
              }
              checked={!isFree && (preferences?.emailOnPodcastInvite ?? true)}
              onCheckedChange={(checked) => handleNotificationToggle('emailOnPodcastInvite', checked)}
              disabled={updatePreferences.isPending || isFree}
              testId="notification-podcast-invite"
              proFeature={isFree}
            /> */}

            {/* Weekly Digest - Email (Pro Feature) */}
           {/*  <NotificationRow
              id="emailWeeklyDigest"
              label="Weekly Digest"
              description={
                isFree
                  ? "Upgrade to Pro to receive email notifications"
                  : "Weekly summary of your podcast activity"
              }
              checked={!isFree && (preferences?.emailWeeklyDigest ?? false)}
              onCheckedChange={(checked) => handleNotificationToggle('emailWeeklyDigest', checked)}
              disabled={updatePreferences.isPending || isFree}
              testId="notification-weekly-digest"
              proFeature={isFree}
            /> */}

            {/* Marketing - Available to all users */}
            <NotificationRow
              id="emailMarketing"
              label="Marketing"
              description="News, updates, and special offers"
              checked={preferences?.emailMarketing ?? false}
              onCheckedChange={(checked) => handleNotificationToggle('emailMarketing', checked)}
              disabled={updatePreferences.isPending}
              testId="notification-marketing"
            />
          </div>
        </SettingsCard>

        {/* Security Section */}
        <SettingsCard className="p-6">
          <SectionHeader
            icon={Shield}
            title="Security"
            description="Manage your password and security settings"
          />

          <Button
            type="button"
            variant="secondary"
            onClick={() => setIsPasswordDialogOpen(true)}
            data-testid="change-password-btn"
          >
            <KeyRound className="w-4 h-4 mr-2" />
            Change Password
          </Button>
        </SettingsCard>

        {/* Sticky Footer with Actions */}
        <div className="sticky bottom-0 pt-4 pb-2 bg-gradient-to-t from-background via-background to-transparent -mx-6 px-6">
          <div className="flex items-center justify-between">
            {/* Unsaved changes indicator */}
            <div className="flex items-center gap-2">
              {hasUnsavedChanges && (
                <span
                  className="text-xs text-amber-400 flex items-center gap-1.5"
                  data-testid="unsaved-changes-indicator"
                  data-changed-fields={changedFields.join(',')}
                >
                  <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />
                  Unsaved changes
                </span>
              )}
            </div>

            <div className="flex gap-3">
              <Button
                type="button"
                variant="ghost"
                onClick={handleCancelClick}
                className="text-muted-foreground hover:text-foreground"
              >
                Cancel
              </Button>
              <Button
                type="submit"
                disabled={updateProfile.isPending || !hasUnsavedChanges}
                data-testid="settings-save-button"
                className="bg-primary hover:bg-primary/90 text-primary-foreground font-medium"
              >
                {updateProfile.isPending ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Saving...
                  </>
                ) : (
                  'Save Changes'
                )}
              </Button>
            </div>
          </div>
        </div>
      </form>

      {/* Danger Zone - Delete Account (F092) */}
      <DeleteAccountSection className="mt-8" />

      {/* Change Password Dialog */}
      <ChangePasswordDialog
        open={isPasswordDialogOpen}
        onOpenChange={setIsPasswordDialogOpen}
        onPasswordChange={handlePasswordChange}
        isLoading={isPasswordChanging}
      />

      {/* Unsaved Changes Dialog */}
      <AlertDialog open={showUnsavedDialog} onOpenChange={setShowUnsavedDialog}>
        <AlertDialogContent className="bg-card border-white/[0.1]">
          <AlertDialogHeader>
            <AlertDialogTitle>Unsaved Changes</AlertDialogTitle>
            <AlertDialogDescription>
              You have unsaved changes. Do you want to save them before leaving?
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel
              onClick={() => handleUnsavedDialogAction('discard')}
              className="border-white/[0.1]"
            >
              Discard
            </AlertDialogCancel>
            <AlertDialogAction
              onClick={() => handleUnsavedDialogAction('save')}
              className="bg-primary hover:bg-primary/90"
            >
              Save Changes
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}

/**
 * Loading skeleton
 */
function SettingsPageSkeleton() {
  return (
    <div className="p-6 md:p-8 space-y-6">
      {/* Profile Picture Skeleton */}
      <div className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-6">
        <div className="flex items-center gap-3 mb-5">
          <Skeleton className="w-10 h-10 rounded-lg" />
          <div>
            <Skeleton className="h-5 w-32" />
            <Skeleton className="h-4 w-48 mt-1" />
          </div>
        </div>
        <div className="flex items-center gap-6">
          <Skeleton className="w-24 h-24 rounded-full" />
          <div className="space-y-2">
            <Skeleton className="h-8 w-28" />
            <Skeleton className="h-4 w-40" />
          </div>
        </div>
      </div>

      {/* Account Info Skeleton */}
      <div className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-6">
        <div className="flex items-center gap-3 mb-5">
          <Skeleton className="w-10 h-10 rounded-lg" />
          <div>
            <Skeleton className="h-5 w-40" />
            <Skeleton className="h-4 w-32 mt-1" />
          </div>
        </div>
        <div className="space-y-4">
          <Skeleton className="h-10 w-full" />
          <div className="grid grid-cols-2 gap-4">
            <Skeleton className="h-10" />
            <Skeleton className="h-10" />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <Skeleton className="h-10" />
            <Skeleton className="h-10" />
          </div>
          <Skeleton className="h-10 w-full" />
        </div>
      </div>

      {/* Appearance Skeleton */}
      <div className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-6">
        <div className="flex items-center gap-3 mb-5">
          <Skeleton className="w-10 h-10 rounded-lg" />
          <Skeleton className="h-5 w-24" />
        </div>
        <div className="grid grid-cols-3 gap-3">
          <Skeleton className="h-20 rounded-xl" />
          <Skeleton className="h-20 rounded-xl" />
          <Skeleton className="h-20 rounded-xl" />
        </div>
      </div>

      {/* Notifications Skeleton */}
      <div className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-6">
        <div className="flex items-center gap-3 mb-5">
          <Skeleton className="w-10 h-10 rounded-lg" />
          <Skeleton className="h-5 w-28" />
        </div>
        <div className="space-y-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="flex items-center justify-between">
              <div className="space-y-1">
                <Skeleton className="h-4 w-32" />
                <Skeleton className="h-3 w-48" />
              </div>
              <Skeleton className="h-6 w-10 rounded-full" />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
