'use client';

import { useRef, useState, useEffect } from 'react';
import { cn } from "@/lib/utils";
import { Play, Pause, Volume2, VolumeX, Maximize2 } from "lucide-react";

interface VideoIntroSectionProps {
  className?: string;
}

export function VideoIntroSection({ className }: VideoIntroSectionProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [isMuted, setIsMuted] = useState(true);
  const [progress, setProgress] = useState(0);
  const [isVisible, setIsVisible] = useState(false);
  const [showControls, setShowControls] = useState(true);
  const controlsTimeoutRef = useRef<NodeJS.Timeout | null>(null);

  // Intersection observer for entrance animation
  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setIsVisible(true);
          observer.disconnect();
        }
      },
      { threshold: 0.2 }
    );

    if (containerRef.current) {
      observer.observe(containerRef.current);
    }

    return () => observer.disconnect();
  }, []);

  // Video progress tracking
  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;

    const handleTimeUpdate = () => {
      const progress = (video.currentTime / video.duration) * 100;
      setProgress(progress);
    };

    const handleEnded = () => {
      setIsPlaying(false);
      setProgress(0);
    };

    video.addEventListener('timeupdate', handleTimeUpdate);
    video.addEventListener('ended', handleEnded);

    return () => {
      video.removeEventListener('timeupdate', handleTimeUpdate);
      video.removeEventListener('ended', handleEnded);
    };
  }, []);

  // Auto-hide controls
  const resetControlsTimeout = () => {
    if (controlsTimeoutRef.current) {
      clearTimeout(controlsTimeoutRef.current);
    }
    setShowControls(true);
    if (isPlaying) {
      controlsTimeoutRef.current = setTimeout(() => {
        setShowControls(false);
      }, 3000);
    }
  };

  const handlePlayPause = () => {
    if (videoRef.current) {
      if (isPlaying) {
        videoRef.current.pause();
      } else {
        videoRef.current.play();
      }
      setIsPlaying(!isPlaying);
      resetControlsTimeout();
    }
  };

  const handleMuteToggle = () => {
    if (videoRef.current) {
      videoRef.current.muted = !isMuted;
      setIsMuted(!isMuted);
    }
  };

  const handleFullscreen = () => {
    if (videoRef.current) {
      if (document.fullscreenElement) {
        document.exitFullscreen();
      } else {
        videoRef.current.requestFullscreen();
      }
    }
  };

  const handleProgressClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (videoRef.current) {
      const rect = e.currentTarget.getBoundingClientRect();
      const clickPosition = (e.clientX - rect.left) / rect.width;
      videoRef.current.currentTime = clickPosition * videoRef.current.duration;
    }
  };

  return (
    <section
      id="video-intro"
      ref={containerRef}
      className={cn(
        "section-padding relative overflow-hidden",
        className
      )}
      data-testid="video-intro-section"
      aria-labelledby="video-intro-heading"
    >
      {/* Background Effects */}
      <div className="absolute inset-0 bg-hero-gradient opacity-50" />

      {/* Decorative Sound Waves */}
      <div className="absolute left-4 md:left-8 top-1/4 opacity-20 hidden md:block">
        <SoundWaveDecoration />
      </div>
      <div className="absolute right-4 md:right-8 bottom-1/4 opacity-20 hidden md:block rotate-180">
        <SoundWaveDecoration />
      </div>

      <div className="container-sonic relative z-10">
        {/* Section Header */}
        <div className={cn(
          "text-center mb-10 md:mb-14",
          isVisible ? "animate-fade-in-up" : "opacity-0"
        )}>
          {/* Badge */}
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full glass mb-6">
            <Play className="w-4 h-4 text-primary" fill="currentColor" />
            <span className="text-sm font-medium">Video Introduction</span>
          </div>

          <h2
            id="video-intro-heading"
            className="text-display-md mb-4"
            style={{ fontFamily: 'var(--font-clash)' }}
          >
            See <span className="text-gradient">PodForger</span> in Action
          </h2>
          <p className="text-body-lg text-muted-foreground max-w-2xl mx-auto">
            Watch how easy it is to transform your favorite topics into engaging,
            personalized podcasts you can enjoy anywhere.
          </p>
        </div>

        {/* Video Container */}
        <div
          className={cn(
            "relative max-w-4xl mx-auto",
            isVisible ? "animate-fade-in-up delay-200" : "opacity-0"
          )}
          onMouseMove={resetControlsTimeout}
          onMouseEnter={() => setShowControls(true)}
        >
          {/* Decorative Frame */}
          <div className="absolute -inset-1 md:-inset-2 rounded-2xl md:rounded-3xl bg-gradient-to-br from-primary/30 via-primary/10 to-sonic-lime/20 blur-sm" />

          {/* Video Frame */}
          <div className="relative glass-elevated rounded-xl md:rounded-2xl overflow-hidden shadow-2xl shadow-primary/10">
            {/* Aspect Ratio Container */}
            <div className="relative aspect-video bg-black/50">
              <video
                ref={videoRef}
                className="w-full h-full object-cover"
                src="/assets/podforger-intro.mp4"
                muted={isMuted}
                playsInline
                preload="metadata"
                poster="/assets/video-poster.jpg"
                aria-label="PodForger introduction video"
              />

              {/* Play/Pause Overlay */}
              <button
                onClick={handlePlayPause}
                className={cn(
                  "absolute inset-0 flex items-center justify-center transition-opacity duration-300",
                  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2",
                  isPlaying && !showControls ? "opacity-0" : "opacity-100",
                  "group cursor-pointer"
                )}
                aria-label={isPlaying ? "Pause video" : "Play video"}
              >
                {/* Central Play Button */}
                <div
                  className={cn(
                    "w-20 h-20 md:w-24 md:h-24 rounded-full flex items-center justify-center transition-all duration-300",
                    "bg-primary/90 backdrop-blur-sm shadow-lg shadow-primary/30",
                    "group-hover:scale-110 group-hover:bg-primary group-hover:shadow-primary/50",
                    isPlaying ? "scale-90 opacity-0" : "scale-100 opacity-100"
                  )}
                >
                  <Play className="w-8 h-8 md:w-10 md:h-10 text-primary-foreground ml-1" fill="currentColor" />
                </div>
              </button>

              {/* Bottom Controls Bar */}
              <div
                className={cn(
                  "absolute bottom-0 left-0 right-0 p-3 md:p-4 transition-all duration-300",
                  "bg-gradient-to-t from-black/80 via-black/40 to-transparent",
                  showControls || !isPlaying ? "opacity-100 translate-y-0" : "opacity-0 translate-y-2"
                )}
              >
                {/* Progress Bar */}
                <div
                  className="w-full h-1 md:h-1.5 bg-white/20 rounded-full mb-3 cursor-pointer group"
                  onClick={handleProgressClick}
                  role="slider"
                  aria-label="Video progress"
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={Math.round(progress)}
                  tabIndex={0}
                >
                  <div
                    className="h-full bg-primary rounded-full relative transition-all group-hover:h-2 group-hover:-mt-0.5"
                    style={{ width: `${progress}%` }}
                  >
                    {/* Playhead */}
                    <div className="absolute right-0 top-1/2 -translate-y-1/2 w-3 h-3 bg-white rounded-full shadow-md opacity-0 group-hover:opacity-100 transition-opacity" />
                  </div>
                </div>

                {/* Control Buttons */}
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 md:gap-3">
                    {/* Play/Pause Button */}
                    <button
                      onClick={handlePlayPause}
                      className="p-2 rounded-full hover:bg-white/10 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                      aria-label={isPlaying ? "Pause" : "Play"}
                    >
                      {isPlaying ? (
                        <Pause className="w-5 h-5 md:w-6 md:h-6 text-white" />
                      ) : (
                        <Play className="w-5 h-5 md:w-6 md:h-6 text-white" fill="currentColor" />
                      )}
                    </button>

                    {/* Mute Button */}
                    <button
                      onClick={handleMuteToggle}
                      className="p-2 rounded-full hover:bg-white/10 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                      aria-label={isMuted ? "Unmute" : "Mute"}
                    >
                      {isMuted ? (
                        <VolumeX className="w-5 h-5 md:w-6 md:h-6 text-white" />
                      ) : (
                        <Volume2 className="w-5 h-5 md:w-6 md:h-6 text-white" />
                      )}
                    </button>
                  </div>

                  {/* Fullscreen Button */}
                  <button
                    onClick={handleFullscreen}
                    className="p-2 rounded-full hover:bg-white/10 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                    aria-label="Toggle fullscreen"
                  >
                    <Maximize2 className="w-5 h-5 md:w-6 md:h-6 text-white" />
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Glow Effect Under Video */}
          <div className="absolute -bottom-4 left-1/4 right-1/4 h-8 bg-primary/20 blur-2xl rounded-full" />
        </div>

        {/* Feature Hints Below Video */}
        <div className={cn(
          "mt-10 md:mt-14 grid grid-cols-1 sm:grid-cols-3 gap-6 max-w-3xl mx-auto",
          isVisible ? "animate-fade-in-up delay-400" : "opacity-0"
        )}>
          {[
            { label: "Quick Setup", desc: "Get started in minutes" },
            { label: "AI-Powered", desc: "Smart content curation" },
            { label: "Listen Anywhere", desc: "All your devices" },
          ].map((item) => (
            <div
              key={item.label}
              className="text-center p-4 rounded-xl glass hover:border-primary/30 transition-colors"
            >
              <p className="text-primary font-semibold text-sm mb-1">
                {item.label}
              </p>
              <p className="text-muted-foreground text-xs">
                {item.desc}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

// Decorative Sound Wave Component (matches HeroSection style)
function SoundWaveDecoration() {
  return (
    <div className="flex items-end gap-1 h-16">
      {[35, 55, 75, 45, 65, 40, 80, 50, 60, 48].map((height, i) => (
        <div
          key={i}
          className="w-1 rounded-full bg-primary/60"
          style={{
            height: `${height}%`,
            animation: `soundWave 1.8s ease-in-out infinite`,
            animationDelay: `${i * 120}ms`,
          }}
        />
      ))}
    </div>
  );
}
