'use client';

import { useEffect, useRef, useState } from 'react';
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { Play, Sparkles, ArrowRight, Pause, Volume2 } from "lucide-react";

interface HeroSectionProps {
  className?: string;
}

const VALUE_PROPS = [
  {
    headline: "Personalized to your interests",
    description: "Topics and news curated just for you",
  },
  {
    headline: "Scheduled delivery, your time",
    description: "Listen when and where you want",
  },
  {
    headline: "Fresh content, always current",
    description: "New stories every day",
  },
];

export function HeroSection({ className }: HeroSectionProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const audioRef = useRef<HTMLAudioElement>(null);
  const [isPlaying, setIsPlaying] = useState(false);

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

  const handlePlayPause = () => {
    if (audioRef.current) {
      if (isPlaying) {
        audioRef.current.pause();
      } else {
        audioRef.current.play();
      }
      setIsPlaying(!isPlaying);
    }
  };

  // Handle audio end
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    const handleEnded = () => setIsPlaying(false);
    audio.addEventListener('ended', handleEnded);
    return () => audio.removeEventListener('ended', handleEnded);
  }, []);

  return (
    <section
      ref={containerRef}
      className={cn(
        "relative min-h-[90vh] flex items-center justify-center overflow-hidden",
        className
      )}
      data-testid="hero-section"
    >
      {/* Hidden Audio Element */}
      <audio ref={audioRef} src="/assets/sample-podcast.mp3" preload="none" />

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
      <div className="absolute left-8 top-1/3 opacity-30 hidden lg:block">
        <SoundWaveVisual />
      </div>
      <div className="absolute right-8 bottom-1/3 opacity-30 hidden lg:block">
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

        {/* New Subheadline */}
        <p className="text-body-xl text-muted-foreground max-w-2xl mx-auto mb-6 animate-fade-in-up delay-200">
          Stay informed with personalized AI podcasts. We gather and curate the latest news
          and topics you care about—delivered as engaging audio you can listen to anywhere.
        </p>

        {/* Library Hint */}
        <p className="text-body-md text-muted-foreground/80 max-w-xl mx-auto mb-10 animate-fade-in-up delay-250">
          Sign up and instantly access our library of curated podcasts—tech news, science updates,
          market insights and more.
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
            onClick={handlePlayPause}
            className="btn-secondary h-14 px-8 text-base group"
            data-testid="audio-preview-button"
          >
            <span className="flex items-center gap-2">
              {isPlaying ? (
                <>
                  <Pause className="w-4 h-4 transition-transform group-hover:scale-110" />
                  Pause Sample
                </>
              ) : (
                <>
                  <Volume2 className="w-4 h-4 transition-transform group-hover:scale-110" />
                  Listen to a Sample
                </>
              )}
            </span>
          </Button>
        </div>

        {/* Value Props Row - Replaces Stats */}
        <div className="mt-16 grid grid-cols-1 sm:grid-cols-3 gap-8 max-w-2xl mx-auto animate-fade-in-up delay-400">
          {VALUE_PROPS.map((prop) => (
            <div key={prop.headline} className="text-center" data-testid="value-prop">
              <p className="text-primary font-semibold text-sm md:text-base mb-1">
                {prop.headline}
              </p>
              <p className="text-muted-foreground text-xs md:text-sm">
                {prop.description}
              </p>
            </div>
          ))}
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
          className="w-1.5 rounded-full bg-primary dark:bg-primary/80"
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
