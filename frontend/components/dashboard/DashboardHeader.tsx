import { cn } from "@/lib/utils";

interface DashboardHeaderProps {
  user: {
    name?: string | null;
    email: string;
  };
  className?: string;
}

export function DashboardHeader({ user, className }: DashboardHeaderProps) {
  // Extract first name from user.name or email
  const firstName = user.name?.split(" ")[0] || user.email.split("@")[0];
  // Capitalize first letter if from email
  const displayName = user.name
    ? firstName
    : firstName.charAt(0).toUpperCase() + firstName.slice(1);

  return (
    <div className={cn("", className)} data-testid="dashboard-header">
      <h1 className="text-3xl md:text-4xl font-bold">Hello, {displayName}</h1>
      <p className="text-gray-600 dark:text-gray-400 mt-2">
        Here&apos;s your Podforger dashboard.
      </p>
    </div>
  );
}
