'use client';

import { useEffect, useRef } from 'react';
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { Play, Sparkles, ArrowRight } from "lucide-react";

interface HeroSectionProps {
  className?: string;
}

export function HeroSection({ className }: HeroSectionProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  // Mouse parallax effect for background elements
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const handleMouseMove = (e: MouseEvent) => {
      const { clientX, clientY } = e;
      const { innerWidth, innerHeight } = window;

      const xPercent = (clientX / innerWidth - 0.5) * 2;
      const yPercent = (clientY / innerHeight - 0.5) * 2;

      const orbs = container.querySelectorAll('.parallax-orb');
      orbs.forEach((orb, i) => {
        const speed = (i + 1) * 10;
        (orb as HTMLElement).style.transform = `translate(${xPercent * speed}px, ${yPercent * speed}px)`;
      });
    };

    window.addEventListener('mousemove', handleMouseMove);
    return () => window.removeEventListener('mousemove', handleMouseMove);
  }, []);

  return (
    <section
      ref={containerRef}
      className={cn(
        "relative min-h-[90vh] flex items-center justify-center overflow-hidden",
        className
      )}
    >
      {/* Background Effects */}
      <div className="absolute inset-0 bg-hero-gradient" />

      {/* Animated Orbs */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        {/* Large green orb - top left */}
        <div
          className="parallax-orb absolute -top-32 -left-32 w-96 h-96 rounded-full transition-transform duration-300 ease-out"
          style={{
            background: 'radial-gradient(circle, rgba(29, 185, 84, 0.15) 0%, transparent 70%)',
          }}
        />
        {/* Medium lime orb - bottom right */}
        <div
          className="parallax-orb absolute -bottom-20 -right-20 w-80 h-80 rounded-full transition-transform duration-300 ease-out"
          style={{
            background: 'radial-gradient(circle, rgba(132, 204, 22, 0.12) 0%, transparent 70%)',
          }}
        />
        {/* Small accent orb - center right */}
        <div
          className="parallax-orb absolute top-1/3 right-1/4 w-48 h-48 rounded-full transition-transform duration-300 ease-out"
          style={{
            background: 'radial-gradient(circle, rgba(16, 185, 129, 0.1) 0%, transparent 70%)',
          }}
        />
      </div>

      {/* Sound Wave Decorations */}
      <div className="absolute left-8 top-1/3 opacity-10 hidden lg:block">
        <SoundWaveVisual />
      </div>
      <div className="absolute right-8 bottom-1/3 opacity-10 hidden lg:block">
        <SoundWaveVisual />
      </div>

      {/* Main Content */}
      <div className="relative container-sonic text-center z-10">
        {/* Badge */}
        <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full glass mb-8 animate-fade-in-up">
          <Sparkles className="w-4 h-4 text-primary" />
          <span className="text-sm font-medium">AI-Powered Podcast Generation</span>
        </div>

        {/* Main Headline */}
        <h1 className="text-display-xl mb-6 animate-fade-in-up delay-100" style={{ fontFamily: 'var(--font-clash)' }}>
          <span className="block">Turn News Into</span>
          <span className="text-gradient">Engaging Podcasts</span>
        </h1>

        {/* Subheadline */}
        <p className="text-body-xl text-muted-foreground max-w-2xl mx-auto mb-10 animate-fade-in-up delay-200">
          Transform RSS feeds into professional multi-speaker podcasts with AI.
          No recording, no editing—just pure audio magic.
        </p>

        {/* CTA Buttons */}
        <div className="flex flex-col sm:flex-row gap-4 justify-center items-center animate-fade-in-up delay-300">
          <Button
            size="lg"
            asChild
            className="btn-primary group h-14 px-8 text-base"
          >
            <Link href="/register" className="flex items-center gap-2">
              Start Creating Free
              <ArrowRight className="w-4 h-4 transition-transform group-hover:translate-x-1" />
            </Link>
          </Button>
          <Button
            size="lg"
            variant="outline"
            asChild
            className="btn-secondary h-14 px-8 text-base group"
          >
            <Link href="#demo" className="flex items-center gap-2">
              <Play className="w-4 h-4 transition-transform group-hover:scale-110" />
              Watch Demo
            </Link>
          </Button>
        </div>

        {/* Stats Row */}
        <div className="mt-16 grid grid-cols-3 gap-8 max-w-lg mx-auto animate-fade-in-up delay-400">
          <StatItem value="10K+" label="Episodes Created" />
          <StatItem value="500+" label="Happy Creators" />
          <StatItem value="4.9" label="User Rating" />
        </div>
      </div>

      {/* Bottom Gradient Fade */}
      <div className="absolute bottom-0 left-0 right-0 h-32 bg-gradient-to-t from-background to-transparent pointer-events-none" />
    </section>
  );
}

// Sound Wave Visual Component
function SoundWaveVisual() {
  return (
    <div className="flex items-end gap-1 h-24">
      {[40, 65, 85, 50, 75, 45, 90, 60, 70, 55].map((height, i) => (
        <div
          key={i}
          className="w-1.5 rounded-full bg-primary/40"
          style={{
            height: `${height}%`,
            animation: `soundWave 1.5s ease-in-out infinite`,
            animationDelay: `${i * 100}ms`,
          }}
        />
      ))}
    </div>
  );
}

// Stat Item Component
function StatItem({ value, label }: { value: string; label: string }) {
  return (
    <div className="text-center">
      <div className="text-2xl md:text-3xl font-bold text-primary mb-1" style={{ fontFamily: 'var(--font-clash)' }}>
        {value}
      </div>
      <div className="text-xs text-muted-foreground uppercase tracking-wider">
        {label}
      </div>
    </div>
  );
}
