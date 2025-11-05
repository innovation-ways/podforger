'use client';

import { useState } from 'react';
import { useAuth, useUpdateUser } from '@/lib/hooks/useAuth';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { toast } from 'sonner';
import { Loader2 } from 'lucide-react';

export default function SettingsPage() {
  const { user, isLoading: userLoading } = useAuth();
  const { mutateAsync: updateUser, isPending } = useUpdateUser();

  const [formData, setFormData] = useState({
    email: '',
    full_name: '',
    password: '',
    confirmPassword: '',
  });

  // Initialize form data when user is loaded
  useState(() => {
    if (user) {
      setFormData((prev) => ({
        ...prev,
        email: user.email || '',
        full_name: user.full_name || '',
      }));
    }
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    // Validate password match if password is being updated
    if (formData.password && formData.password !== formData.confirmPassword) {
      toast.error('Passwords do not match');
      return;
    }

    try {
      // Build update payload - only include fields that have changed
      const updates: Record<string, string> = {};

      if (formData.email !== user?.email) {
        updates.email = formData.email;
      }

      if (formData.full_name !== (user?.full_name || '')) {
        updates.full_name = formData.full_name;
      }

      if (formData.password) {
        updates.password = formData.password;
      }

      // If no changes, show message
      if (Object.keys(updates).length === 0) {
        toast.info('No changes to save');
        return;
      }

      await updateUser(updates);
      toast.success('Settings updated successfully');

      // Clear password fields
      setFormData((prev) => ({
        ...prev,
        password: '',
        confirmPassword: '',
      }));
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : 'Failed to update settings'
      );
    }
  };

  if (userLoading) {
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

              <div>
                <Label htmlFor="full_name">Full Name</Label>
                <Input
                  id="full_name"
                  type="text"
                  value={formData.full_name}
                  onChange={(e) =>
                    setFormData({ ...formData, full_name: e.target.value })
                  }
                  placeholder="John Doe"
                  data-testid="settings-fullname-input"
                />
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
                setFormData({
                  email: user?.email || '',
                  full_name: user?.full_name || '',
                  password: '',
                  confirmPassword: '',
                });
                toast.info('Changes discarded');
              }}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={isPending}
              data-testid="settings-save-button"
            >
              {isPending ? (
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
