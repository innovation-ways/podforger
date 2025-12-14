import { cn } from "@/lib/utils";

interface DashboardHeaderProps {
  user: {
    name?: string | null;
    firstName?: string | null;
    email: string;
  };
  className?: string;
}

export function DashboardHeader({ user, className }: DashboardHeaderProps) {
  // Priority: firstName (from profile) > name (split) > email username
  let displayName: string;

  if (user.firstName) {
    // Use firstName directly from user profile
    displayName = user.firstName;
  } else if (user.name) {
    // Extract first name from full name
    displayName = user.name.split(" ")[0];
  } else {
    // Fallback to email username, capitalized
    const emailName = user.email.split("@")[0];
    displayName = emailName.charAt(0).toUpperCase() + emailName.slice(1);
  }

  return (
    <div className={cn("", className)} data-testid="dashboard-header">
      <h1 className="text-3xl md:text-4xl font-bold">Hello, {displayName}</h1>
      <p className="text-gray-600 dark:text-gray-400 mt-2">
        Here&apos;s your Podforger dashboard.
      </p>
    </div>
  );
}
