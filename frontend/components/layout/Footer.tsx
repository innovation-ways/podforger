'use client';

import Link from "next/link";
import { Headphones, Github, Mail, Twitter, Linkedin, ArrowUpRight } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";

interface FooterProps {
  className?: string;
}

const FOOTER_LINKS = {
  product: [
    { label: 'Features', href: '/#features' },
    { label: 'Pricing', href: '/#pricing' },
    { label: 'Library', href: '/library' },
    { label: 'API', href: '/api-docs', external: true },
  ],
  company: [
    { label: 'About', href: '/about' },
    { label: 'Blog', href: '/blog' },
    { label: 'Careers', href: '/careers' },
    { label: 'Contact', href: '/contact' },
  ],
  legal: [
    { label: 'Privacy', href: '/privacy' },
    { label: 'Terms', href: '/terms' },
    { label: 'Cookies', href: '/cookies' },
  ],
};

const SOCIAL_LINKS = [
  { icon: Twitter, href: 'https://twitter.com/podforger', label: 'Twitter' },
  { icon: Github, href: 'https://github.com/podforger', label: 'GitHub' },
  { icon: Linkedin, href: 'https://linkedin.com/company/podforger', label: 'LinkedIn' },
];

// Pre-computed waveform heights (deterministic to avoid hydration mismatch)
// Using a simple hash-like pattern based on index
const WAVEFORM_HEIGHTS = [
  47, 52, 38, 61, 45, 58, 42, 67, 35, 54,
  48, 63, 41, 56, 49, 72, 38, 59, 44, 65,
  51, 68, 36, 57, 43, 62, 47, 71, 39, 55,
  50, 66, 40, 58, 46, 69, 37, 60, 45, 64,
  52, 70, 35, 56, 42, 61, 48, 73, 38, 57,
  49, 67, 41, 59, 44, 68, 50, 74, 36, 55,
  46, 65, 39, 60, 47, 70, 43, 58, 51, 66,
  37, 54, 48, 69, 40, 61, 45, 72, 52, 63,
  38, 56, 49, 67, 42, 59, 46, 71, 35, 57,
  50, 68, 41, 62, 44, 65, 48, 73, 39, 54,
];

const WAVEFORM_OPACITIES = [
  0.5, 0.7, 0.4, 0.8, 0.6, 0.9, 0.45, 0.75, 0.55, 0.85,
  0.5, 0.7, 0.4, 0.8, 0.6, 0.9, 0.45, 0.75, 0.55, 0.85,
  0.5, 0.7, 0.4, 0.8, 0.6, 0.9, 0.45, 0.75, 0.55, 0.85,
  0.5, 0.7, 0.4, 0.8, 0.6, 0.9, 0.45, 0.75, 0.55, 0.85,
  0.5, 0.7, 0.4, 0.8, 0.6, 0.9, 0.45, 0.75, 0.55, 0.85,
  0.5, 0.7, 0.4, 0.8, 0.6, 0.9, 0.45, 0.75, 0.55, 0.85,
  0.5, 0.7, 0.4, 0.8, 0.6, 0.9, 0.45, 0.75, 0.55, 0.85,
  0.5, 0.7, 0.4, 0.8, 0.6, 0.9, 0.45, 0.75, 0.55, 0.85,
  0.5, 0.7, 0.4, 0.8, 0.6, 0.9, 0.45, 0.75, 0.55, 0.85,
  0.5, 0.7, 0.4, 0.8, 0.6, 0.9, 0.45, 0.75, 0.55, 0.85,
];

export function Footer({ className }: FooterProps) {
  const currentYear = new Date().getFullYear();

  return (
    <footer
      role="contentinfo"
      className={cn(
        "relative border-t border-border/50",
        "bg-gradient-to-b from-transparent to-card/30",
        className
      )}
    >
      <div className="container-sonic py-16">
        {/* Main Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-12 gap-12 lg:gap-8">
          {/* Brand Column */}
          <div className="lg:col-span-4">
            <Link href="/" className="flex items-center gap-3 group mb-6">
              <div className="w-10 h-10 rounded-xl bg-primary flex items-center justify-center transition-all duration-300 group-hover:scale-105 group-hover:glow-green">
                <Headphones className="w-5 h-5 text-primary-foreground" />
              </div>
              <span className="text-xl font-semibold" style={{ fontFamily: 'var(--font-clash)' }}>
                PodForger
              </span>
            </Link>
            <p className="text-muted-foreground text-body-md mb-6 max-w-xs">
              Transform news feeds into engaging podcasts with AI. No recording, no editing—just pure audio magic.
            </p>

            {/* Newsletter */}
            <div className="relative">
              <input
                type="email"
                placeholder="Enter your email"
                className="input-sonic pr-32 w-full"
              />
              <Button
                size="sm"
                className="absolute right-1.5 top-1/2 -translate-y-1/2 rounded-lg bg-primary text-primary-foreground hover:bg-primary/90"
              >
                Subscribe
              </Button>
            </div>
          </div>

          {/* Links Columns */}
          <div className="lg:col-span-2">
            <h3 className="text-sm font-semibold mb-4">Product</h3>
            <ul className="space-y-3">
              {FOOTER_LINKS.product.map((link) => (
                <li key={link.href}>
                  <Link
                    href={link.href}
                    className="text-muted-foreground hover:text-foreground transition-colors text-sm inline-flex items-center gap-1"
                    {...(link.external && { target: '_blank', rel: 'noopener noreferrer' })}
                  >
                    {link.label}
                    {link.external && <ArrowUpRight className="w-3 h-3" />}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          <div className="lg:col-span-2">
            <h3 className="text-sm font-semibold mb-4">Company</h3>
            <ul className="space-y-3">
              {FOOTER_LINKS.company.map((link) => (
                <li key={link.href}>
                  <Link
                    href={link.href}
                    className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                  >
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          <div className="lg:col-span-2">
            <h3 className="text-sm font-semibold mb-4">Legal</h3>
            <ul className="space-y-3">
              {FOOTER_LINKS.legal.map((link) => (
                <li key={link.href}>
                  <Link
                    href={link.href}
                    className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                  >
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Social Column */}
          <div className="lg:col-span-2">
            <h3 className="text-sm font-semibold mb-4">Connect</h3>
            <div className="flex gap-3">
              {SOCIAL_LINKS.map((social) => {
                const Icon = social.icon;
                return (
                  <a
                    key={social.label}
                    href={social.href}
                    target="_blank"
                    rel="noopener noreferrer"
                    aria-label={social.label}
                    className={cn(
                      "w-10 h-10 rounded-xl flex items-center justify-center",
                      "bg-card border border-border/50",
                      "text-muted-foreground hover:text-primary hover:border-primary/50",
                      "transition-all duration-300 hover:scale-105"
                    )}
                  >
                    <Icon className="w-5 h-5" />
                  </a>
                );
              })}
            </div>

            {/* Contact */}
            <a
              href="mailto:hello@podforger.ai"
              className="mt-4 inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-primary transition-colors"
            >
              <Mail className="w-4 h-4" />
              hello@podforger.ai
            </a>
          </div>
        </div>

        {/* Bottom Bar */}
        <div className="mt-16 pt-8 border-t border-border/50 flex flex-col md:flex-row justify-between items-center gap-4">
          <p className="text-sm text-muted-foreground">
            © {currentYear} PodForger. All rights reserved.
          </p>

          {/* Status */}
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-primary"></span>
            </span>
            All systems operational
          </div>
        </div>
      </div>

      {/* Decorative Sound Wave */}
      <div className="absolute bottom-0 left-0 right-0 h-1 overflow-hidden opacity-20">
        <div className="flex gap-0.5 h-full">
          {WAVEFORM_HEIGHTS.map((height, i) => (
            <div
              key={i}
              className="flex-1 bg-primary rounded-t"
              style={{
                height: `${height}%`,
                opacity: WAVEFORM_OPACITIES[i],
              }}
            />
          ))}
        </div>
      </div>
    </footer>
  );
}
