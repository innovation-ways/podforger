'use client';

import { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import Image from "next/image";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/shared/ThemeToggle";
import { cn } from "@/lib/utils";

interface PublicHeaderProps {
  className?: string;
}

export function PublicHeader({ className }: PublicHeaderProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const pathname = usePathname();

  // Only show navigation links on the landing page
  const showNavLinks = pathname === '/';

  // Handle scroll for header background
  useEffect(() => {
    const handleScroll = () => {
      const isScrolled = window.scrollY > 20;
      setScrolled(isScrolled);
    };

    // Check initial scroll position on mount
    handleScroll();

    // Use passive listener for better performance
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const handleSmoothScroll = (e: React.MouseEvent<HTMLAnchorElement>, targetId: string) => {
    e.preventDefault();
    setMobileMenuOpen(false);

    const element = document.getElementById(targetId);
    if (element) {
      element.scrollIntoView({ behavior: 'smooth' });
    }
  };

  // Lock body scroll when mobile menu is open
  useEffect(() => {
    if (mobileMenuOpen) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = '';
    }
    return () => {
      document.body.style.overflow = '';
    };
  }, [mobileMenuOpen]);

  return (
    <>
      <header
        role="banner"
        data-testid="public-header"
        data-scrolled={scrolled ? "true" : "false"}
        className={cn(
          "fixed top-0 left-0 right-0 z-50 transition-all duration-300",
          scrolled
            ? "bg-background/80 backdrop-blur-lg border-b border-border/50 py-3"
            : "bg-transparent py-5",
          className
        )}
      >
        <nav
          role="navigation"
          aria-label="Main navigation"
          className="container-sonic flex items-center justify-between"
        >
          {/* Logo */}
          <a
            href="#"
            onClick={(e) => {
              e.preventDefault();
              window.scrollTo({ top: 0, behavior: 'smooth' });
            }}
            className="flex items-center gap-3 group cursor-pointer"
          >
            {/* Animated Logo Icon */}
            <div className="relative">
              <div className="w-10 h-10 rounded-xl overflow-hidden transition-all duration-300 group-hover:scale-105 group-hover:glow-green">
                <Image
                  src="/assets/default_podcast_logo.png"
                  alt="PodForger Logo"
                  width={40}
                  height={40}
                  className="object-cover"
                />
              </div>
              {/* Pulse ring on hover */}
              <div className="absolute inset-0 rounded-xl bg-primary/30 scale-100 opacity-0 group-hover:scale-150 group-hover:opacity-100 transition-all duration-500 pointer-events-none" />
            </div>
            <span className="text-xl font-semibold tracking-tight" style={{ fontFamily: 'var(--font-clash)' }}>
              PodForger
            </span>
          </a>

          {/* Desktop Navigation - Only show on landing page */}
          {showNavLinks && (
            <div className="hidden md:flex items-center gap-1">
              <Link
                href="/#video-intro"
                className="nav-link"
                onClick={(e) => handleSmoothScroll(e, 'video-intro')}
              >
                Explore
              </Link>
              <Link
                href="/#features"
                className="nav-link"
                onClick={(e) => handleSmoothScroll(e, 'features')}
              >
                Features
              </Link>
              <Link
                href="/#pricing"
                className="nav-link"
                onClick={(e) => handleSmoothScroll(e, 'pricing')}
              >
                Pricing
              </Link>
            </div>
          )}

          {/* Actions */}
          <div className="flex items-center gap-3">
            <ThemeToggle />

            <div className="hidden md:flex items-center gap-3">
              <Button
                variant="ghost"
                asChild
                data-testid="header-login-button"
                className="text-muted-foreground hover:text-foreground hover:bg-white/5"
              >
                <Link href="/auth/signin">Log In</Link>
              </Button>
              <Button
                asChild
                data-testid="header-signup-button"
                className="bg-primary text-primary-foreground hover:bg-primary/90 rounded-full px-6 transition-all duration-300 hover:scale-105 hover:glow-green"
              >
                <Link href="/register">Get Started</Link>
              </Button>
            </div>

            {/* Mobile Menu Button */}
            <Button
              variant="ghost"
              size="icon"
              className="md:hidden relative z-50 w-10 h-10"
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              aria-label="Toggle menu"
              aria-expanded={mobileMenuOpen}
            >
              <div className="relative w-6 h-6">
                <span className={cn(
                  "absolute top-1 left-0 w-6 h-0.5 bg-current transition-all duration-300",
                  mobileMenuOpen && "top-3 rotate-45"
                )} />
                <span className={cn(
                  "absolute top-3 left-0 w-6 h-0.5 bg-current transition-all duration-300",
                  mobileMenuOpen && "opacity-0 translate-x-3"
                )} />
                <span className={cn(
                  "absolute top-5 left-0 w-6 h-0.5 bg-current transition-all duration-300",
                  mobileMenuOpen && "top-3 -rotate-45"
                )} />
              </div>
            </Button>
          </div>
        </nav>
      </header>

      {/* Mobile Menu Overlay */}
      <div
        className={cn(
          "fixed inset-0 z-40 md:hidden transition-all duration-500",
          mobileMenuOpen
            ? "opacity-100 pointer-events-auto"
            : "opacity-0 pointer-events-none"
        )}
        role="navigation"
        aria-label="Mobile navigation"
        data-testid="mobile-menu"
      >
        {/* Backdrop */}
        <div
          className="absolute inset-0 bg-background/98 backdrop-blur-xl"
          onClick={() => setMobileMenuOpen(false)}
        />

        {/* Menu Content */}
        <div className={cn(
          "relative h-full flex flex-col justify-center items-center transition-all duration-500 delay-100",
          mobileMenuOpen ? "opacity-100 translate-y-0" : "opacity-0 translate-y-4"
        )}>
          {/* Navigation Links */}
          {showNavLinks && (
            <nav className="flex flex-col items-center gap-8 mb-12">
              <Link
                href="/#video-intro"
                className={cn(
                  "text-3xl font-semibold transition-all duration-300 hover:text-primary",
                  "focus:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 rounded-lg px-2",
                  "animate-fade-in-up delay-100"
                )}
                style={{ fontFamily: 'var(--font-clash)' }}
                onClick={(e) => handleSmoothScroll(e, 'video-intro')}
              >
                Explore
              </Link>
              <Link
                href="/#features"
                className={cn(
                  "text-3xl font-semibold transition-all duration-300 hover:text-primary",
                  "focus:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 rounded-lg px-2",
                  "animate-fade-in-up delay-200"
                )}
                style={{ fontFamily: 'var(--font-clash)' }}
                onClick={(e) => handleSmoothScroll(e, 'features')}
              >
                Features
              </Link>
              <Link
                href="/#pricing"
                className={cn(
                  "text-3xl font-semibold transition-all duration-300 hover:text-primary",
                  "focus:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 rounded-lg px-2",
                  "animate-fade-in-up delay-300"
                )}
                style={{ fontFamily: 'var(--font-clash)' }}
                onClick={(e) => handleSmoothScroll(e, 'pricing')}
              >
                Pricing
              </Link>
            </nav>
          )}

          {/* CTA Buttons */}
          <div className={cn(
            "flex flex-col gap-4 w-full max-w-xs px-4",
            "animate-fade-in-up delay-400"
          )}>
            <Button
              variant="outline"
              className="w-full h-14 text-lg rounded-full border-border hover:border-primary hover:bg-primary/10"
              asChild
              data-testid="mobile-login-button"
            >
              <Link href="/auth/signin">Log In</Link>
            </Button>
            <Button
              className="w-full h-14 text-lg rounded-full bg-primary text-primary-foreground hover:bg-primary/90 hover:glow-green transition-all duration-300"
              asChild
              data-testid="mobile-signup-button"
            >
              <Link href="/register">Get Started Free</Link>
            </Button>
          </div>

          {/* Sound Wave Decoration */}
          <div className="absolute bottom-20 left-1/2 -translate-x-1/2 opacity-20">
            <div className="sound-wave scale-150">
              <div className="bar" />
              <div className="bar" />
              <div className="bar" />
              <div className="bar" />
              <div className="bar" />
            </div>
          </div>
        </div>
      </div>

      {/* Spacer for fixed header */}
      <div className="h-20" />
    </>
  );
}
