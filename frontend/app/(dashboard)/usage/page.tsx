import { FeatureGate } from "@/components/tier/FeatureGate";

/**
 * Usage Analytics page - Pro feature
 *
 * Shows detailed usage analytics for Pro users
 * Free users see LockedFeature component with upgrade CTA
 */
export default function UsagePage() {
  return (
    <FeatureGate feature="has_analytics">
      <div className="p-8">
        <div className="max-w-4xl mx-auto text-center py-12">
          <h1 className="text-3xl font-bold mb-4">Usage Analytics</h1>
          <p className="text-lg text-gray-600 dark:text-gray-400">
            Detailed usage analytics coming in Module 3B
          </p>
        </div>
      </div>
    </FeatureGate>
  );
}
