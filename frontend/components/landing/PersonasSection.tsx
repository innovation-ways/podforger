'use client';

import { cn } from "@/lib/utils";
import { Card, CardContent } from "@/components/ui/card";
import { Car, Briefcase, Lightbulb } from "lucide-react";

interface PersonasSectionProps {
  className?: string;
}

const PERSONAS = [
  {
    title: "The Commuter",
    tagline: "Catch up on the drive",
    description: "Tech news during your commute",
    icon: Car,
    gradient: "from-blue-500/20 to-cyan-500/10",
  },
  {
    title: "The Busy Professional",
    tagline: "Stay informed, save time",
    description: "Key updates without endless reading",
    icon: Briefcase,
    gradient: "from-purple-500/20 to-violet-500/10",
  },
  {
    title: "The Curious Mind",
    tagline: "Explore new topics",
    description: "Discover stories you'd never have time to read",
    icon: Lightbulb,
    gradient: "from-amber-500/20 to-orange-500/10",
  },
];

export function PersonasSection({ className }: PersonasSectionProps) {
  return (
    <section
      className={cn("py-20", className)}
      data-testid="personas-section"
    >
      <div className="container mx-auto px-4">
        <h2
          className="text-3xl md:text-4xl font-bold text-center mb-4"
          style={{ fontFamily: 'var(--font-clash)' }}
        >
          Perfect For You
        </h2>
        <p className="text-muted-foreground text-center mb-12 max-w-2xl mx-auto">
          Whether you&apos;re commuting, working, or just curious, PodForger delivers news your way.
        </p>

        <div className="grid md:grid-cols-3 gap-6 max-w-5xl mx-auto">
          {PERSONAS.map((persona) => {
            const Icon = persona.icon;
            return (
              <Card
                key={persona.title}
                className={cn(
                  "group relative overflow-hidden",
                  "border border-border/50 hover:border-primary/30",
                  "hover:shadow-xl hover:shadow-primary/5",
                  "transition-all duration-300 hover:-translate-y-1"
                )}
                data-testid="persona-card"
              >
                {/* Gradient Background on Hover */}
                <div
                  className={cn(
                    "absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500",
                    `bg-gradient-to-br ${persona.gradient}`
                  )}
                />

                <CardContent className="relative p-6 text-center">
                  {/* Icon */}
                  <div className={cn(
                    "w-16 h-16 rounded-xl flex items-center justify-center mx-auto mb-4",
                    "bg-primary/10 group-hover:bg-primary/20",
                    "transition-all duration-300 group-hover:scale-110"
                  )}>
                    <Icon className="w-8 h-8 text-primary" />
                  </div>

                  {/* Title */}
                  <h3
                    className="text-xl font-semibold mb-2 group-hover:text-primary transition-colors"
                    style={{ fontFamily: 'var(--font-clash)' }}
                  >
                    {persona.title}
                  </h3>

                  {/* Tagline */}
                  <p className="text-primary text-sm mb-2 font-medium">
                    &ldquo;{persona.tagline}&rdquo;
                  </p>

                  {/* Description */}
                  <p className="text-muted-foreground text-sm">
                    {persona.description}
                  </p>
                </CardContent>
              </Card>
            );
          })}
        </div>
      </div>
    </section>
  );
}
