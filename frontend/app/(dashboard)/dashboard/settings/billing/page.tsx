'use client';

import { useAuth } from '@/lib/hooks/useAuth';
import { Loader2, CreditCard, Mail, Calendar } from 'lucide-react';

export default function BillingPage() {
  const { user, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Loader2 className="w-8 h-8 animate-spin text-purple-600" />
      </div>
    );
  }

  return (
    <div className="p-8" data-testid="billing-page">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-3xl font-bold mb-2">Billing & Subscription</h1>
        <p className="text-gray-600 dark:text-gray-400 mb-8">
          Manage your subscription and billing information
        </p>

        {/* Current Plan Section */}
        <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6 mb-6">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <CreditCard className="w-5 h-5" />
            Current Plan
          </h2>

          <div className="bg-gradient-to-r from-purple-50 to-blue-50 dark:from-purple-900/20 dark:to-blue-900/20 rounded-lg p-6 mb-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-2xl font-bold text-purple-600 dark:text-purple-400">
                  Free Plan
                </h3>
                <p className="text-gray-600 dark:text-gray-400 mt-1">
                  Currently active
                </p>
              </div>
              <div className="text-right">
                <p className="text-3xl font-bold">$0</p>
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  per month
                </p>
              </div>
            </div>

            <div className="border-t border-gray-200 dark:border-gray-700 pt-4 mt-4">
              <h4 className="font-semibold mb-2">Plan includes:</h4>
              <ul className="space-y-2 text-sm text-gray-600 dark:text-gray-400">
                <li className="flex items-start gap-2">
                  <span className="text-green-600 dark:text-green-400 mt-0.5">
                    ✓
                  </span>
                  <span>Basic podcast generation features</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-600 dark:text-green-400 mt-0.5">
                    ✓
                  </span>
                  <span>Up to 5 podcasts per month</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-600 dark:text-green-400 mt-0.5">
                    ✓
                  </span>
                  <span>Standard voice options</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-600 dark:text-green-400 mt-0.5">
                    ✓
                  </span>
                  <span>Community support</span>
                </li>
              </ul>
            </div>
          </div>

          <div className="text-center">
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
              Want more features? Premium plans coming soon!
            </p>
            <div className="inline-block bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg px-4 py-2">
              <p className="text-sm text-blue-700 dark:text-blue-300">
                📧 We&apos;ll notify you at{' '}
                <span className="font-semibold">{user?.email}</span> when
                premium plans are available
              </p>
            </div>
          </div>
        </div>

        {/* Billing Information - Placeholder */}
        <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6 mb-6">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <Mail className="w-5 h-5" />
            Billing Information
          </h2>

          <div className="space-y-4">
            <div className="flex items-center justify-between py-3 border-b border-gray-200 dark:border-gray-700">
              <div>
                <p className="font-medium">Email for receipts</p>
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  {user?.email}
                </p>
              </div>
            </div>

            <div className="bg-gray-50 dark:bg-gray-900 rounded-lg p-4">
              <p className="text-sm text-gray-600 dark:text-gray-400">
                Payment method information will appear here once billing is
                enabled for your account.
              </p>
            </div>
          </div>
        </div>

        {/* Billing History - Placeholder */}
        <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <Calendar className="w-5 h-5" />
            Billing History
          </h2>

          <div className="bg-gray-50 dark:bg-gray-900 rounded-lg p-8 text-center">
            <Calendar className="w-12 h-12 mx-auto mb-3 text-gray-400" />
            <p className="text-gray-600 dark:text-gray-400 mb-1">
              No billing history yet
            </p>
            <p className="text-sm text-gray-500 dark:text-gray-500">
              Your invoices and payment history will appear here
            </p>
          </div>
        </div>

        {/* Footer Note */}
        <div className="mt-8 text-center">
          <p className="text-sm text-gray-500 dark:text-gray-500">
            This is a temporary billing page. Full billing features will be
            added in a future update.
          </p>
        </div>
      </div>
    </div>
  );
}
