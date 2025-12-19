'use client';

import { cn } from "@/lib/utils";
import { MousePointerClick, Search, Headphones } from "lucide-react";

interface HowItWorksSectionProps {
  className?: string;
}

const STEPS = [
  {
    number: 1,
    title: "Choose Your Topics",
    description: "Pick news categories and interests that matter to you",
    icon: MousePointerClick,
  },
  {
    number: 2,
    title: "We Gather & Curate",
    description: "AI finds and curates relevant stories daily",
    icon: Search,
  },
  {
    number: 3,
    title: "Listen Anywhere",
    description: "Episodes ready when you are, on any device",
    icon: Headphones,
  },
];

export function HowItWorksSection({ className }: HowItWorksSectionProps) {
  return (
    <section
      className={cn("py-20 bg-muted/30", className)}
      id="how-it-works"
      data-testid="how-it-works-section"
    >
      <div className="container mx-auto px-4">
        <h2
          className="text-3xl md:text-4xl font-bold text-center mb-12"
          style={{ fontFamily: 'var(--font-clash)' }}
        >
          How It Works
        </h2>

        <div className="grid md:grid-cols-3 gap-8 max-w-5xl mx-auto relative">
          {/* Connecting Line (desktop only) */}
          <div className="hidden md:block absolute top-10 left-[15%] right-[15%] h-0.5 bg-border z-0" />

          {STEPS.map((step) => {
            const Icon = step.icon;
            return (
              <div
                key={step.number}
                className="text-center relative z-10"
                data-testid="how-it-works-step"
              >
                {/* Number circle with icon */}
                <div className="relative inline-flex items-center justify-center mb-6">
                  <div className="w-20 h-20 rounded-full bg-primary text-primary-foreground flex items-center justify-center shadow-lg shadow-primary/20">
                    <Icon className="w-8 h-8" />
                  </div>
                  {/* Step number badge */}
                  <div className="absolute -top-2 -right-2 w-8 h-8 rounded-full bg-background border-2 border-primary flex items-center justify-center text-sm font-bold text-primary">
                    {step.number}
                  </div>
                </div>

                <h3
                  className="text-xl font-semibold mb-2"
                  style={{ fontFamily: 'var(--font-clash)' }}
                >
                  {step.title}
                </h3>
                <p className="text-muted-foreground max-w-xs mx-auto">
                  {step.description}
                </p>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
