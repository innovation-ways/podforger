'use client';

import { useEffect, useRef, useState } from 'react';
import { Sparkles, Users, Calendar, Zap, Globe, Shield } from "lucide-react";
import { cn } from "@/lib/utils";

interface Feature {
  id: string;
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  description: string;
  gradient: string;
}

const FEATURES: Feature[] = [
  {
    id: "ai-powered",
    icon: Sparkles,
    title: "AI-Powered Generation",
    description: "Advanced AI transforms news articles into natural, engaging podcast scripts with multiple speakers.",
    gradient: "from-emerald-500/20 to-green-500/10",
  },
  {
    id: "multi-voice",
    icon: Users,
    title: "Multi-Voice Conversations",
    description: "Create dynamic discussions with multiple AI hosts, each with unique personalities and voices.",
    gradient: "from-cyan-500/20 to-teal-500/10",
  },
  {
    id: "easy-scheduling",
    icon: Calendar,
    title: "Automated Scheduling",
    description: "Set it and forget it—PodForger generates episodes automatically on your schedule.",
    gradient: "from-violet-500/20 to-purple-500/10",
  },
  {
    id: "instant-generation",
    icon: Zap,
    title: "Instant Generation",
    description: "From RSS feed to fully produced podcast in minutes, not hours. No editing required.",
    gradient: "from-amber-500/20 to-orange-500/10",
  },
  {
    id: "multi-language",
    icon: Globe,
    title: "Multi-Language Support",
    description: "Generate podcasts in multiple languages with native-sounding voices and accurate pronunciations.",
    gradient: "from-rose-500/20 to-pink-500/10",
  },
  {
    id: "secure",
    icon: Shield,
    title: "Enterprise Security",
    description: "SOC 2 compliant infrastructure with encrypted data storage and secure API access.",
    gradient: "from-blue-500/20 to-indigo-500/10",
  },
];

interface FeatureCardsSectionProps {
  className?: string;
}

export function FeatureCardsSection({ className }: FeatureCardsSectionProps) {
  const [visibleCards, setVisibleCards] = useState<Set<string>>(new Set());
  const observerRef = useRef<IntersectionObserver | null>(null);

  useEffect(() => {
    observerRef.current = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            const id = entry.target.getAttribute('data-feature-id');
            if (id) {
              setVisibleCards((prev) => new Set([...prev, id]));
            }
          }
        });
      },
      { threshold: 0.2, rootMargin: '50px' }
    );

    return () => observerRef.current?.disconnect();
  }, []);

  useEffect(() => {
    const cards = document.querySelectorAll('[data-feature-id]');
    cards.forEach((card) => observerRef.current?.observe(card));

    return () => {
      cards.forEach((card) => observerRef.current?.unobserve(card));
    };
  }, []);

  return (
    <section className={cn("section-padding relative overflow-hidden", className)} id="features">
      {/* Background Mesh */}
      <div className="absolute inset-0 bg-mesh-gradient opacity-50" />

      <div className="container-sonic relative">
        {/* Section Header */}
        <div className="text-center mb-16">
          <span className="text-label text-primary mb-4 block">Features</span>
          <h2 className="text-display-md mb-6" style={{ fontFamily: 'var(--font-clash)' }}>
            Why Choose <span className="text-gradient">PodForger</span>?
          </h2>
          <p className="text-body-lg text-muted-foreground max-w-2xl mx-auto">
            Everything you need to create professional podcasts with AI—no recording required.
          </p>
        </div>

        {/* Feature Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {FEATURES.map((feature, index) => (
            <FeatureCard
              key={feature.id}
              feature={feature}
              index={index}
              isVisible={visibleCards.has(feature.id)}
            />
          ))}
        </div>
      </div>
    </section>
  );
}

interface FeatureCardProps {
  feature: Feature;
  index: number;
  isVisible: boolean;
}

function FeatureCard({ feature, index, isVisible }: FeatureCardProps) {
  const Icon = feature.icon;

  return (
    <div
      data-feature-id={feature.id}
      data-testid="feature-card"
      className={cn(
        "group relative p-8 rounded-2xl transition-all duration-500",
        "bg-card/50 backdrop-blur-sm",
        "border border-border/50 hover:border-primary/30",
        "hover:shadow-xl hover:shadow-primary/5",
        "hover:-translate-y-1",
        isVisible
          ? "opacity-100 translate-y-0"
          : "opacity-0 translate-y-8"
      )}
      style={{
        transitionDelay: isVisible ? `${index * 100}ms` : '0ms',
      }}
    >
      {/* Gradient Background on Hover */}
      <div
        className={cn(
          "absolute inset-0 rounded-2xl opacity-0 group-hover:opacity-100 transition-opacity duration-500",
          `bg-gradient-to-br ${feature.gradient}`
        )}
      />

      {/* Content */}
      <div className="relative">
        {/* Icon */}
        <div className={cn(
          "w-14 h-14 rounded-xl flex items-center justify-center mb-6",
          "bg-primary/10 group-hover:bg-primary/20",
          "transition-all duration-300 group-hover:scale-110 group-hover:glow-green"
        )}>
          <Icon className="w-7 h-7 text-primary" />
        </div>

        {/* Title */}
        <h3
          className="text-xl font-semibold mb-3 group-hover:text-primary transition-colors"
          style={{ fontFamily: 'var(--font-clash)' }}
        >
          {feature.title}
        </h3>

        {/* Description */}
        <p className="text-muted-foreground text-body-md leading-relaxed">
          {feature.description}
        </p>
      </div>

      {/* Corner Accent */}
      <div className="absolute top-0 right-0 w-20 h-20 overflow-hidden rounded-tr-2xl opacity-0 group-hover:opacity-100 transition-opacity duration-500">
        <div className="absolute top-0 right-0 w-16 h-16 bg-gradient-to-bl from-primary/10 to-transparent transform rotate-45 translate-x-8 -translate-y-8" />
      </div>
    </div>
  );
}
