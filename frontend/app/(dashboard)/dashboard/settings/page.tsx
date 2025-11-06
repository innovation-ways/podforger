'use client';

import { useState, useEffect, useRef } from 'react';
import { useAuth } from '@/lib/hooks/useAuth';
import { useUserProfile, useUpdateUserProfile } from '@/lib/hooks/useUserProfile';
import { useUserPreferences, useUpdateUserPreferences } from '@/lib/hooks/useUserProfile';
import { useUploadAvatar, useDeleteAvatar, useAvatarInfo } from '@/lib/hooks/useUserProfile';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import { toast } from 'sonner';
import { Loader2, Upload, X, User as UserIcon } from 'lucide-react';
import Image from 'next/image';

// Timezone list (common timezones)
const TIMEZONES = [
  'UTC',
  'America/New_York',
  'America/Chicago',
  'America/Denver',
  'America/Los_Angeles',
  'America/Toronto',
  'Europe/London',
  'Europe/Paris',
  'Europe/Berlin',
  'Asia/Tokyo',
  'Asia/Shanghai',
  'Asia/Dubai',
  'Australia/Sydney',
];

// Country list (ISO 3166-1 alpha-2)
const COUNTRIES = [
  { code: 'US', name: 'United States' },
  { code: 'CA', name: 'Canada' },
  { code: 'GB', name: 'United Kingdom' },
  { code: 'DE', name: 'Germany' },
  { code: 'FR', name: 'France' },
  { code: 'ES', name: 'Spain' },
  { code: 'IT', name: 'Italy' },
  { code: 'JP', name: 'Japan' },
  { code: 'CN', name: 'China' },
  { code: 'AU', name: 'Australia' },
];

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
    password: '',
    confirmPassword: '',
  });

  const [avatarPreview, setAvatarPreview] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  // Initialize form data when profile is loaded
  useEffect(() => {
    if (profile) {
      setFormData((prev) => ({
        ...prev,
        email: profile.email || '',
        first_name: profile.first_name || '',
        last_name: profile.last_name || '',
        timezone: profile.timezone || 'UTC',
        country: profile.country || '',
        preferred_language: profile.preferred_language || 'en',
      }));
    }
  }, [profile]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    // Validate password match if password is being updated
    if (formData.password && formData.password !== formData.confirmPassword) {
      toast.error('Passwords do not match');
      return;
    }

    try {
      // Build update payload - only include fields that have changed
      const updates: any = {};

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

      if (formData.password) {
        updates.password = formData.password;
      }

      // If no changes, show message
      if (Object.keys(updates).length === 0) {
        toast.info('No changes to save');
        return;
      }

      await updateProfile.mutateAsync(updates);
      toast.success('Profile updated successfully');

      // Clear password fields
      setFormData((prev) => ({
        ...prev,
        password: '',
        confirmPassword: '',
      }));
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : 'Failed to update profile'
      );
    }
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
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to delete avatar');
    }
  };

  const handleThemeChange = async (theme: 'light' | 'dark' | 'system') => {
    try {
      await updatePreferences.mutateAsync({ theme });
      toast.success('Theme updated successfully');
    } catch (error) {
      toast.error('Failed to update theme');
    }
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

  const currentAvatarUrl = avatarInfo?.has_avatar ? avatarInfo.avatar_url : null;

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
                {avatarPreview || currentAvatarUrl ? (
                  <Image
                    src={avatarPreview || currentAvatarUrl || ''}
                    alt="Profile avatar"
                    fill
                    className="object-cover"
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
                    placeholder="John"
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
                    placeholder="Doe"
                    data-testid="settings-lastname-input"
                  />
                </div>
              </div>

              <div>
                <Label htmlFor="timezone">Timezone</Label>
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
                    {TIMEZONES.map((tz) => (
                      <SelectItem key={tz} value={tz}>
                        {tz}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="country">Country</Label>
                  <Select
                    value={formData.country}
                    onValueChange={(value) =>
                      setFormData({ ...formData, country: value })
                    }
                  >
                    <SelectTrigger id="country" data-testid="settings-country-select">
                      <SelectValue placeholder="Select country" />
                    </SelectTrigger>
                    <SelectContent>
                      {COUNTRIES.map((country) => (
                        <SelectItem key={country.code} value={country.code}>
                          {country.name}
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
                  variant={preferences?.theme === 'light' ? 'default' : 'outline'}
                  onClick={() => handleThemeChange('light')}
                  disabled={updatePreferences.isPending}
                  className="w-full"
                >
                  Light
                </Button>
                <Button
                  type="button"
                  variant={preferences?.theme === 'dark' ? 'default' : 'outline'}
                  onClick={() => handleThemeChange('dark')}
                  disabled={updatePreferences.isPending}
                  className="w-full"
                >
                  Dark
                </Button>
                <Button
                  type="button"
                  variant={preferences?.theme === 'system' ? 'default' : 'outline'}
                  onClick={() => handleThemeChange('system')}
                  disabled={updatePreferences.isPending}
                  className="w-full"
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
            <h2 className="text-xl font-semibold mb-4">Change Password</h2>
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
              Leave blank to keep your current password. Password must be at
              least 12 characters with uppercase, lowercase, number, and special
              character.
            </p>

            <div className="space-y-4">
              <div>
                <Label htmlFor="password">New Password</Label>
                <Input
                  id="password"
                  type="password"
                  value={formData.password}
                  onChange={(e) =>
                    setFormData({ ...formData, password: e.target.value })
                  }
                  placeholder="Enter new password"
                  data-testid="settings-password-input"
                />
              </div>

              <div>
                <Label htmlFor="confirmPassword">Confirm New Password</Label>
                <Input
                  id="confirmPassword"
                  type="password"
                  value={formData.confirmPassword}
                  onChange={(e) =>
                    setFormData({
                      ...formData,
                      confirmPassword: e.target.value,
                    })
                  }
                  placeholder="Confirm new password"
                  data-testid="settings-confirm-password-input"
                />
              </div>
            </div>
          </div>

          {/* Action Buttons */}
          <div className="flex justify-end gap-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                if (profile) {
                  setFormData({
                    email: profile.email || '',
                    first_name: profile.first_name || '',
                    last_name: profile.last_name || '',
                    timezone: profile.timezone || 'UTC',
                    country: profile.country || '',
                    preferred_language: profile.preferred_language || 'en',
                    password: '',
                    confirmPassword: '',
                  });
                  toast.info('Changes discarded');
                }
              }}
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
      </div>
    </div>
  );
}
