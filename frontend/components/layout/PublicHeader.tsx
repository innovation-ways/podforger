'use client';

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { MicIcon, MenuIcon, XIcon } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/shared/ThemeToggle";
import { cn } from "@/lib/utils";

interface PublicHeaderProps {
  className?: string;
}

export function PublicHeader({ className }: PublicHeaderProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const pathname = usePathname();

  // Only show navigation links on the landing page
  const showNavLinks = pathname === '/';

  const handleSmoothScroll = (e: React.MouseEvent<HTMLAnchorElement>, targetId: string) => {
    e.preventDefault();
    setMobileMenuOpen(false);

    const element = document.getElementById(targetId);
    if (element) {
      element.scrollIntoView({ behavior: 'smooth' });
    }
  };

  return (
    <header
      role="banner"
      className={cn(
        "sticky top-0 z-50 bg-white/80 dark:bg-gray-900/80 backdrop-blur-md border-b border-gray-200 dark:border-gray-800",
        className
      )}
    >
      <nav role="navigation" aria-label="Main navigation" className="max-w-7xl mx-auto px-4 h-16 flex items-center justify-between">
        {/* Logo */}
        <Link href="/" className="flex items-center gap-2">
          <MicIcon className="w-6 h-6 text-purple-600 dark:text-purple-400" aria-hidden="true" />
          <span className="text-xl font-bold">PodForger</span>
        </Link>

        {/* Desktop Navigation - Only show on landing page */}
        {showNavLinks && (
          <div className="hidden md:flex items-center gap-6">
            <Link
              href="/#features"
              className="text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors"
              onClick={(e) => handleSmoothScroll(e, 'features')}
            >
              Features
            </Link>
            <Link
              href="/#explore"
              className="text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors"
              onClick={(e) => handleSmoothScroll(e, 'explore')}
            >
              Explore
            </Link>
            <Link
              href="/#pricing"
              className="text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors"
              onClick={(e) => handleSmoothScroll(e, 'pricing')}
            >
              Pricing
            </Link>
          </div>
        )}

        {/* Actions */}
        <div className="flex items-center gap-4">
          <ThemeToggle />

          <div className="hidden md:flex items-center gap-2">
            <Button variant="ghost" asChild data-testid="header-login-button">
              <Link href="/login">Log In</Link>
            </Button>
            <Button asChild data-testid="header-signup-button">
              <Link href="/register">Sign Up</Link>
            </Button>
          </div>

          {/* Mobile Menu Button */}
          <Button
            variant="ghost"
            size="icon"
            className="md:hidden"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-label="Toggle menu"
            aria-expanded={mobileMenuOpen}
          >
            {mobileMenuOpen ? (
              <XIcon className="w-6 h-6" aria-hidden="true" />
            ) : (
              <MenuIcon className="w-6 h-6" aria-hidden="true" />
            )}
          </Button>
        </div>
      </nav>

      {/* Mobile Menu */}
      {mobileMenuOpen && (
        <div
          className="md:hidden border-t border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 animate-in slide-in-from-top duration-200"
          role="navigation"
          aria-label="Mobile navigation"
          data-testid="mobile-menu"
        >
          <div className="px-4 py-4 space-y-4">
            {/* Only show navigation links on landing page */}
            {showNavLinks && (
              <>
                <Link
                  href="/#features"
                  className="block text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors py-2"
                  onClick={(e) => handleSmoothScroll(e, 'features')}
                >
                  Features
                </Link>
                <Link
                  href="/#explore"
                  className="block text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors py-2"
                  onClick={(e) => handleSmoothScroll(e, 'explore')}
                >
                  Explore
                </Link>
                <Link
                  href="/#pricing"
                  className="block text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors py-2"
                  onClick={(e) => handleSmoothScroll(e, 'pricing')}
                >
                  Pricing
                </Link>
              </>
            )}

            <div className={cn(
              "space-y-2",
              showNavLinks && "pt-4 border-t border-gray-200 dark:border-gray-800"
            )}>
              <Button variant="outline" className="w-full" asChild data-testid="mobile-login-button">
                <Link href="/login">Log In</Link>
              </Button>
              <Button className="w-full" asChild data-testid="mobile-signup-button">
                <Link href="/register">Sign Up</Link>
              </Button>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
