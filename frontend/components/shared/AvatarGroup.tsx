import { Avatar, AvatarImage, AvatarFallback } from "@/components/ui/avatar";

interface AvatarGroupProps {
  casters: {
    caster_id: number;
    name: string;
    avatar_url: string;
  }[];
  max?: number;
}

/**
 * Display group of caster avatars with overflow count
 * Shows up to `max` avatars, then +N for remaining
 */
export function AvatarGroup({ casters, max = 3 }: AvatarGroupProps) {
  const displayedCasters = casters.slice(0, max);
  const remaining = casters.length - max;

  return (
    <div className="flex -space-x-2">
      {displayedCasters.map((caster) => (
        <Avatar
          key={caster.caster_id}
          className="border-2 border-white dark:border-gray-800"
        >
          <AvatarImage src={caster.avatar_url} alt={caster.name} />
          <AvatarFallback>{caster.name[0].toUpperCase()}</AvatarFallback>
        </Avatar>
      ))}
      {remaining > 0 && (
        <div className="w-10 h-10 rounded-full bg-gray-200 dark:bg-gray-700 flex items-center justify-center text-sm font-semibold border-2 border-white dark:border-gray-800">
          +{remaining}
        </div>
      )}
    </div>
  );
}
