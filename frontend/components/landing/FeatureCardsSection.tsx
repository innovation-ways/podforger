import { Card, CardHeader, CardTitle, CardContent, CardDescription } from "@/components/ui/card";
import { SparklesIcon, UsersIcon, CalendarIcon } from "lucide-react";
import { cn } from "@/lib/utils";

interface Feature {
  id: string;
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  description: string;
}

const FEATURES: Feature[] = [
  {
    id: "ai-powered",
    icon: SparklesIcon,
    title: "AI-Powered Generation",
    description: "Advanced AI transforms news articles into natural, engaging podcast scripts with multiple speakers.",
  },
  {
    id: "multi-voice",
    icon: UsersIcon,
    title: "Multi-Voice Conversations",
    description: "Create dynamic discussions with multiple AI hosts, each with unique personalities and voices.",
  },
  {
    id: "easy-scheduling",
    icon: CalendarIcon,
    title: "Automated Scheduling",
    description: "Set it and forget it—PodForger generates episodes automatically on your schedule.",
  },
];

interface FeatureCardsSectionProps {
  className?: string;
}

export function FeatureCardsSection({ className }: FeatureCardsSectionProps) {
  return (
    <section className={cn("py-16 px-4 md:py-24", className)} id="features">
      <div className="max-w-7xl mx-auto">
        {/* Section Header */}
        <div className="text-center mb-12">
          <h2 className="text-3xl md:text-4xl font-bold mb-4">
            Why Choose <span className="text-purple-600 dark:text-purple-400">PodForger</span>?
          </h2>
          <p className="text-lg text-gray-600 dark:text-gray-300 max-w-2xl mx-auto">
            Everything you need to create professional podcasts with AI—no recording required.
          </p>
        </div>

        {/* Feature Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {FEATURES.map((feature) => (
            <Card key={feature.id} className="text-center" data-testid="feature-card">
              <CardHeader>
                <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-purple-100 dark:bg-purple-900/30 flex items-center justify-center">
                  <feature.icon className="w-8 h-8 text-purple-600 dark:text-purple-400" />
                </div>
                <CardTitle>{feature.title}</CardTitle>
              </CardHeader>
              <CardContent>
                <CardDescription className="text-base">
                  {feature.description}
                </CardDescription>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </section>
  );
}
