'use client';

import { useState, useEffect, useRef } from 'react';
import { useTheme } from 'next-themes';
import { useAuth } from '@/lib/hooks/useAuth';
import { useUserProfile, useUpdateUserProfile } from '@/lib/hooks/useUserProfile';
import { useUserPreferences, useUpdateUserPreferences } from '@/lib/hooks/useUserProfile';
import { useUploadAvatar, useDeleteAvatar, useAvatarInfo } from '@/lib/hooks/useUserProfile';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue, SelectSeparator } from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import { toast } from 'sonner';
import { Loader2, Upload, X, User as UserIcon, KeyRound } from 'lucide-react';
import Image from 'next/image';
import { getOrderedCountries, getTimezonesForCountry, TOP_COUNTRIES, getCountryByCode } from '@/lib/data/countries';
import { ChangePasswordDialog } from '@/components/settings/ChangePasswordDialog';
import { useRouter } from 'next/navigation';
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

export default function SettingsPage() {
  const router = useRouter();
  const { theme, setTheme } = useTheme();
  const { user, isLoading: userLoading } = useAuth();
  const { data: profile, isLoading: profileLoading } = useUserProfile();
  const { data: preferences, isLoading: preferencesLoading } = useUserPreferences();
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
  const [availableTimezones, setAvailableTimezones] = useState(getTimezonesForCountry(null));
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);
  const [showUnsavedDialog, setShowUnsavedDialog] = useState(false);
  const [pendingAction, setPendingAction] = useState<'cancel' | 'navigate' | null>(null);
  const [pendingNavigationUrl, setPendingNavigationUrl] = useState<string | null>(null);
  const [avatarError, setAvatarError] = useState(false);
  const [avatarBlobUrl, setAvatarBlobUrl] = useState<string | null>(null);

  // Initialize form data when profile and preferences are loaded
  useEffect(() => {
    if (profile) {
      const newCountry = profile.country || '';
      setFormData((prev) => ({
        ...prev,
        email: profile.email || '',
        first_name: profile.first_name || '',
        last_name: profile.last_name || '',
        timezone: profile.timezone || 'UTC',
        country: newCountry,
        preferred_language: profile.preferred_language || 'en',
        theme: (preferences?.theme as 'light' | 'dark' | 'system') || 'system',
      }));

      // Update available timezones based on country
      if (newCountry) {
        setAvailableTimezones(getTimezonesForCountry(newCountry));
      }
    }
  }, [profile, preferences]);

  // Note: Theme syncing from backend is handled by ThemeSynchronizer component in root layout
  // This page only manages the preview and save logic for theme changes

  // Detect unsaved changes by comparing form data with original profile/preferences
  useEffect(() => {
    if (!profile || !preferences) {
      setHasUnsavedChanges(false);
      return;
    }

    const hasChanges =
      formData.email !== (profile.email || '') ||
      formData.first_name !== (profile.first_name || '') ||
      formData.last_name !== (profile.last_name || '') ||
      formData.timezone !== (profile.timezone || 'UTC') ||
      formData.country !== (profile.country || '') ||
      formData.preferred_language !== (profile.preferred_language || 'en') ||
      formData.theme !== (preferences.theme || 'system');

    setHasUnsavedChanges(hasChanges);
  }, [formData, profile, preferences]);

  // Warn user before leaving page with unsaved changes (browser close/refresh)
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

  // Block client-side navigation when there are unsaved changes
  useEffect(() => {
    const handleLinkClick = (e: MouseEvent) => {
      if (!hasUnsavedChanges) return;

      const target = e.target as HTMLElement;
      const link = target.closest('a[href]') as HTMLAnchorElement | null;

      if (link && link.href && !link.href.includes('#') && link.href.startsWith(window.location.origin)) {
        e.preventDefault();
        e.stopPropagation();

        // Extract the path from the full URL
        const url = new URL(link.href);
        setPendingNavigationUrl(url.pathname);
        setPendingAction('navigate');
        setShowUnsavedDialog(true);
      }
    };

    // Capture phase to intercept before any other handlers
    document.addEventListener('click', handleLinkClick, true);
    return () => document.removeEventListener('click', handleLinkClick, true);
  }, [hasUnsavedChanges]);

  // Reset avatar error when URL changes (new avatar uploaded)
  // IMPORTANT: All hooks must be at the top of the component, before any other code
  useEffect(() => {
    setAvatarError(false);
  }, [avatarInfo?.avatar_url, avatarInfo?.avatar_updated_date]);

  // Fetch avatar as blob with authentication when avatar info changes
  useEffect(() => {
    let isMounted = true;
    let blobUrl: string | null = null;

    async function fetchAvatarBlob() {
      console.log('[Avatar Fetch] Starting fetch, avatarInfo:', {
        has_avatar: avatarInfo?.has_avatar,
        avatar_url: avatarInfo?.avatar_url,
        avatar_updated_date: avatarInfo?.avatar_updated_date
      });

      if (!avatarInfo?.has_avatar || !avatarInfo.avatar_url) {
        console.log('[Avatar Fetch] No avatar to fetch');
        if (blobUrl) {
          URL.revokeObjectURL(blobUrl);
        }
        setAvatarBlobUrl(null);
        return;
      }

      try {
        const token = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;
        if (!token) {
          console.error('[Avatar Fetch] No auth token found');
          return;
        }

        const backendUrl = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';
        const url = `${backendUrl}${avatarInfo.avatar_url}?t=${avatarInfo.avatar_updated_date || ''}`;
        console.log('[Avatar Fetch] Fetching from URL:', url);

        const response = await fetch(url, {
          headers: {
            'Authorization': `Bearer ${token}`
          },
          credentials: 'include'
        });

        console.log('[Avatar Fetch] Response status:', response.status, response.statusText);

        if (!response.ok) {
          console.error('[Avatar Fetch] Failed with status:', response.status);
          setAvatarError(true);
          return;
        }

        const blob = await response.blob();
        console.log('[Avatar Fetch] Blob received, size:', blob.size, 'type:', blob.type);

        if (isMounted) {
          blobUrl = URL.createObjectURL(blob);
          console.log('[Avatar Fetch] Blob URL created:', blobUrl);
          setAvatarBlobUrl(blobUrl);
        }
      } catch (error) {
        console.error('[Avatar Fetch] Error:', error);
        if (isMounted) {
          setAvatarError(true);
        }
      }
    }

    fetchAvatarBlob();

    // Cleanup: revoke blob URL when component unmounts or avatar changes
    return () => {
      isMounted = false;
      if (blobUrl) {
        console.log('[Avatar Fetch] Cleaning up blob URL:', blobUrl);
        URL.revokeObjectURL(blobUrl);
      }
    };
  }, [avatarInfo?.has_avatar, avatarInfo?.avatar_url, avatarInfo?.avatar_updated_date]);

  // Construct full backend URL for avatar with cache busting using avatar_updated_date
  const backendUrl = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';
  const currentAvatarUrl = avatarInfo?.has_avatar && avatarInfo.avatar_url
    ? `${backendUrl}${avatarInfo.avatar_url}?t=${avatarInfo.avatar_updated_date || ''}`
    : null;

  const handleCountryChange = (countryCode: string) => {
    setFormData({ ...formData, country: countryCode });

    // Update available timezones based on selected country
    const timezones = getTimezonesForCountry(countryCode);
    setAvailableTimezones(timezones);

    // If current timezone is not in the new list, reset to first option
    const currentTimezoneValid = timezones.some(tz => tz.value === formData.timezone);
    if (!currentTimezoneValid && timezones.length > 0) {
      setFormData(prev => ({ ...prev, timezone: timezones[0].value }));
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    try {
      // Build update payload - only include fields that have changed
      const updates: any = {};
      const preferenceUpdates: any = {};

      if (formData.email !== profile?.email) {
        updates.email = formData.email;
      }

      if (formData.first_name !== (profile?.first_name || '')) {
        updates.first_name = formData.first_name;
      }

      if (formData.last_name !== (profile?.last_name || '')) {
        updates.last_name = formData.last_name;
      }

      if (formData.timezone !== profile?.timezone) {
        updates.timezone = formData.timezone;
      }

      if (formData.country !== (profile?.country || '')) {
        updates.country = formData.country || null;
      }

      if (formData.preferred_language !== profile?.preferred_language) {
        updates.preferred_language = formData.preferred_language;
      }

      // Check if theme has changed
      if (formData.theme !== preferences?.theme) {
        preferenceUpdates.theme = formData.theme;
      }

      // If no changes, show message
      if (Object.keys(updates).length === 0 && Object.keys(preferenceUpdates).length === 0) {
        toast.info('No changes to save');
        return;
      }

      // Save profile updates if any
      if (Object.keys(updates).length > 0) {
        await updateProfile.mutateAsync(updates);
      }

      // Save preference updates if any
      if (Object.keys(preferenceUpdates).length > 0) {
        await updatePreferences.mutateAsync(preferenceUpdates);
      }

      toast.success('Settings updated successfully');
      setHasUnsavedChanges(false); // Clear unsaved changes flag after successful save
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
        first_name: profile.first_name || '',
        last_name: profile.last_name || '',
        timezone: profile.timezone || 'UTC',
        country: newCountry,
        preferred_language: profile.preferred_language || 'en',
        theme: originalTheme,
      });

      // Revert theme to original (both next-themes and manual DOM)
      setTheme(originalTheme);

      // Manually revert theme DOM classes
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

      // Reset timezones based on original country
      if (newCountry) {
        setAvailableTimezones(getTimezonesForCountry(newCountry));
      }
      setHasUnsavedChanges(false);
      toast.info('Changes discarded');
    }
  };

  const handleUnsavedDialogAction = async (action: 'save' | 'discard') => {
    if (action === 'save') {
      // Save changes first
      await handleSubmit(new Event('submit') as any);

      // If we were trying to navigate, do it now
      if (pendingAction === 'navigate' && pendingNavigationUrl) {
        router.push(pendingNavigationUrl);
      }
    } else if (action === 'discard') {
      if (pendingAction === 'cancel') {
        handleCancelAction();
      } else if (pendingAction === 'navigate' && pendingNavigationUrl) {
        // Discard changes and navigate
        router.push(pendingNavigationUrl);
      }
    }
    setShowUnsavedDialog(false);
    setPendingAction(null);
    setPendingNavigationUrl(null);
  };

  const handlePasswordChange = async (currentPassword: string, newPassword: string) => {
    // Password changes are handled separately via the backend authentication endpoint
    // For now, we'll use the same update profile endpoint with password field
    await updateProfile.mutateAsync({ password: newPassword });
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Validate file type
    if (!file.type.startsWith('image/')) {
      toast.error('Please select an image file');
      return;
    }

    // Validate file size (5MB max)
    if (file.size > 5 * 1024 * 1024) {
      toast.error('Image must be less than 5MB');
      return;
    }

    setSelectedFile(file);

    // Create preview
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
      // Reset file input to allow selecting the same file again
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
      // Query refetch handles cache busting via avatar_updated_date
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
      // Reset file input
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
      // Query refetch handles cache busting via avatar_updated_date
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to delete avatar');
    }
  };

  const handleThemeChange = (newTheme: 'light' | 'dark' | 'system') => {
    // Update form state
    setFormData({ ...formData, theme: newTheme });

    // Apply theme immediately for visual preview (not saved yet)
    setTheme(newTheme);

    // Manually apply theme since next-themes setTheme() may not work immediately
    // Remove all theme classes
    document.documentElement.classList.remove('light', 'dark');

    // Apply new theme class
    if (newTheme !== 'system') {
      document.documentElement.classList.add(newTheme);
      document.documentElement.style.colorScheme = newTheme;
    } else {
      // For system theme, detect system preference
      const systemTheme = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
      document.documentElement.classList.add(systemTheme);
      document.documentElement.style.colorScheme = systemTheme;
    }

    // Update localStorage so next-themes stays in sync
    localStorage.setItem('theme', newTheme);
  };

  const handleNotificationToggle = async (key: string, value: boolean) => {
    try {
      await updatePreferences.mutateAsync({ [key]: value });
      toast.success('Notification preferences updated');
    } catch (error) {
      toast.error('Failed to update notification preferences');
    }
  };

  if (userLoading || profileLoading || preferencesLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Loader2 className="w-8 h-8 animate-spin text-purple-600" />
      </div>
    );
  }

  return (
    <div className="p-8" data-testid="settings-page">
      <div className="max-w-2xl mx-auto">
        <h1 className="text-3xl font-bold mb-2">Account Settings</h1>
        <p className="text-gray-600 dark:text-gray-400 mb-8">
          Manage your account information and preferences
        </p>

        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Profile Picture Section */}
          <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
            <h2 className="text-xl font-semibold mb-4">Profile Picture</h2>

            <div className="flex items-center gap-6">
              {/* Avatar Display */}
              <div className="relative w-24 h-24 rounded-full overflow-hidden bg-gray-100 dark:bg-gray-700 flex items-center justify-center">
                {(avatarPreview || avatarBlobUrl) && !avatarError ? (
                  <Image
                    src={avatarPreview || avatarBlobUrl || ''}
                    alt="Profile avatar"
                    fill
                    className="object-cover"
                    unoptimized={true}
                    onError={() => {
                      // Show placeholder on error instead of hiding
                      setAvatarError(true);
                    }}
                  />
                ) : (
                  <UserIcon className="w-12 h-12 text-gray-400" />
                )}
              </div>

              {/* Avatar Actions */}
              <div className="flex-1 space-y-2">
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
                    >
                      {uploadAvatar.isPending ? (
                        <>
                          <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                          Uploading...
                        </>
                      ) : (
                        <>
                          <Upload className="w-4 h-4 mr-2" />
                          Upload
                        </>
                      )}
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      onClick={() => {
                        setSelectedFile(null);
                        setAvatarPreview(null);
                        // Reset file input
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
                    >
                      Choose Photo
                    </Button>
                    {currentAvatarUrl && (
                      <Button
                        type="button"
                        variant="outline"
                        onClick={handleAvatarDelete}
                        disabled={deleteAvatar.isPending}
                        size="sm"
                      >
                        {deleteAvatar.isPending ? (
                          <>
                            <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                            Deleting...
                          </>
                        ) : (
                          <>
                            <X className="w-4 h-4 mr-2" />
                            Remove
                          </>
                        )}
                      </Button>
                    )}
                  </div>
                )}
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  JPG, PNG or WebP. Max 5MB. Will be resized to 512x512.
                </p>
              </div>
            </div>
          </div>

          {/* Account Information Section */}
          <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
            <h2 className="text-xl font-semibold mb-4">Account Information</h2>

            <div className="space-y-4">
              <div>
                <Label htmlFor="email">Email Address</Label>
                <Input
                  id="email"
                  type="email"
                  value={formData.email}
                  onChange={(e) =>
                    setFormData({ ...formData, email: e.target.value })
                  }
                  placeholder="your.email@example.com"
                  required
                  data-testid="settings-email-input"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="first_name">First Name</Label>
                  <Input
                    id="first_name"
                    type="text"
                    value={formData.first_name}
                    onChange={(e) =>
                      setFormData({ ...formData, first_name: e.target.value })
                    }
                    placeholder=""
                    data-testid="settings-firstname-input"
                  />
                </div>

                <div>
                  <Label htmlFor="last_name">Last Name</Label>
                  <Input
                    id="last_name"
                    type="text"
                    value={formData.last_name}
                    onChange={(e) =>
                      setFormData({ ...formData, last_name: e.target.value })
                    }
                    placeholder=""
                    data-testid="settings-lastname-input"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="country">Country</Label>
                  <Select
                    value={formData.country}
                    onValueChange={handleCountryChange}
                  >
                    <SelectTrigger id="country" data-testid="settings-country-select">
                      <SelectValue placeholder="Select country">
                        {formData.country && getCountryByCode(formData.country) ? (
                          <span className="flex items-center gap-2">
                            <span>{getCountryByCode(formData.country)?.flag}</span>
                            <span>{getCountryByCode(formData.country)?.name}</span>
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
                  <Label htmlFor="preferred_language">Language</Label>
                  <Select
                    value={formData.preferred_language}
                    onValueChange={(value) =>
                      setFormData({ ...formData, preferred_language: value })
                    }
                  >
                    <SelectTrigger id="preferred_language" data-testid="settings-language-select">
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
                <Label htmlFor="timezone">
                  Timezone <span className="text-red-500">*</span>
                </Label>
                <Select
                  value={formData.timezone}
                  onValueChange={(value) =>
                    setFormData({ ...formData, timezone: value })
                  }
                >
                  <SelectTrigger id="timezone" data-testid="settings-timezone-select">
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
                <p className="text-xs text-gray-600 dark:text-gray-400 mt-1">
                  * The Timezone is used when scheduling Podcast Episodes
                </p>
              </div>

              {/* Account Status (Read-only) */}
              <div className="pt-4 border-t border-gray-200 dark:border-gray-700">
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span className="text-gray-600 dark:text-gray-400">
                      Account Status:
                    </span>
                    <span className="ml-2 font-medium">
                      {user?.is_active ? (
                        <span className="text-green-600 dark:text-green-400">
                          Active
                        </span>
                      ) : (
                        <span className="text-red-600 dark:text-red-400">
                          Inactive
                        </span>
                      )}
                    </span>
                  </div>
                  <div>
                    <span className="text-gray-600 dark:text-gray-400">
                      Account Type:
                    </span>
                    <span className="ml-2 font-medium">
                      {user?.is_superuser ? 'Admin' : 'User'}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Appearance Section */}
          <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
            <h2 className="text-xl font-semibold mb-4">Appearance</h2>
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
              Customize how PodForger looks on your device
            </p>

            <div className="space-y-3">
              <Label>Theme</Label>
              <div className="grid grid-cols-3 gap-3">
                <Button
                  type="button"
                  variant={formData.theme === 'light' ? 'default' : 'outline'}
                  onClick={() => handleThemeChange('light')}
                  className="w-full"
                  data-testid="theme-light-button"
                >
                  Light
                </Button>
                <Button
                  type="button"
                  variant={formData.theme === 'dark' ? 'default' : 'outline'}
                  onClick={() => handleThemeChange('dark')}
                  className="w-full"
                  data-testid="theme-dark-button"
                >
                  Dark
                </Button>
                <Button
                  type="button"
                  variant={formData.theme === 'system' ? 'default' : 'outline'}
                  onClick={() => handleThemeChange('system')}
                  className="w-full"
                  data-testid="theme-system-button"
                >
                  System
                </Button>
              </div>
            </div>
          </div>

          {/* Notification Preferences Section */}
          <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
            <h2 className="text-xl font-semibold mb-4">Notification Preferences</h2>
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
              Choose which notifications you want to receive
            </p>

            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label htmlFor="email_on_episode_complete">Episode Complete</Label>
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    Get notified when an episode finishes generating
                  </p>
                </div>
                <Switch
                  id="email_on_episode_complete"
                  checked={preferences?.email_on_episode_complete ?? true}
                  onCheckedChange={(checked) =>
                    handleNotificationToggle('email_on_episode_complete', checked)
                  }
                  disabled={updatePreferences.isPending}
                />
              </div>

              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label htmlFor="email_on_episode_error">Episode Error</Label>
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    Get notified when an episode generation fails
                  </p>
                </div>
                <Switch
                  id="email_on_episode_error"
                  checked={preferences?.email_on_episode_error ?? true}
                  onCheckedChange={(checked) =>
                    handleNotificationToggle('email_on_episode_error', checked)
                  }
                  disabled={updatePreferences.isPending}
                />
              </div>

              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label htmlFor="email_on_podcast_invite">Podcast Invite</Label>
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    Get notified when someone invites you to a podcast
                  </p>
                </div>
                <Switch
                  id="email_on_podcast_invite"
                  checked={preferences?.email_on_podcast_invite ?? true}
                  onCheckedChange={(checked) =>
                    handleNotificationToggle('email_on_podcast_invite', checked)
                  }
                  disabled={updatePreferences.isPending}
                />
              </div>

              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label htmlFor="email_weekly_digest">Weekly Digest</Label>
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    Receive a weekly summary of your podcast activity
                  </p>
                </div>
                <Switch
                  id="email_weekly_digest"
                  checked={preferences?.email_weekly_digest ?? false}
                  onCheckedChange={(checked) =>
                    handleNotificationToggle('email_weekly_digest', checked)
                  }
                  disabled={updatePreferences.isPending}
                />
              </div>

              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label htmlFor="email_marketing">Marketing Emails</Label>
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    Receive news, updates, and special offers
                  </p>
                </div>
                <Switch
                  id="email_marketing"
                  checked={preferences?.email_marketing ?? false}
                  onCheckedChange={(checked) =>
                    handleNotificationToggle('email_marketing', checked)
                  }
                  disabled={updatePreferences.isPending}
                />
              </div>
            </div>
          </div>

          {/* Password Section */}
          <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
            <h2 className="text-xl font-semibold mb-4">Security</h2>
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
              Manage your password and security settings
            </p>

            <Button
              type="button"
              variant="outline"
              onClick={() => setIsPasswordDialogOpen(true)}
              data-testid="change-password-btn"
              className="w-full sm:w-auto"
            >
              <KeyRound className="w-4 h-4 mr-2" />
              Change Password
            </Button>
          </div>

          {/* Action Buttons */}
          <div className="flex justify-end gap-4">
            <Button
              type="button"
              variant="outline"
              onClick={handleCancelClick}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={updateProfile.isPending}
              data-testid="settings-save-button"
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
        </form>

        {/* Change Password Dialog */}
        <ChangePasswordDialog
          open={isPasswordDialogOpen}
          onOpenChange={setIsPasswordDialogOpen}
          onPasswordChange={handlePasswordChange}
          isLoading={updateProfile.isPending}
        />

        {/* Unsaved Changes Dialog */}
        <AlertDialog open={showUnsavedDialog} onOpenChange={setShowUnsavedDialog}>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Unsaved Changes</AlertDialogTitle>
              <AlertDialogDescription>
                You have unsaved changes in your settings. Do you want to save them before leaving?
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel onClick={() => handleUnsavedDialogAction('discard')}>
                Discard Changes
              </AlertDialogCancel>
              <AlertDialogAction onClick={() => handleUnsavedDialogAction('save')}>
                Save Changes
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </div>
    </div>
  );
}
