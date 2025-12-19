'use client';

import Link from 'next/link';
import Image from 'next/image';

// Pre-generate deterministic wave values to avoid hydration mismatch
function generateWaveValues(count: number) {
  return Array.from({ length: count }, (_, i) => ({
    height: 20 + Math.sin(i * 0.3) * 30 + (Math.sin(i * 0.7) * 15 + 15),
    opacity: 0.3 + (Math.sin(i * 0.5) * 0.35 + 0.35),
  }));
}

const WAVE_VALUES = generateWaveValues(100);

export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen flex flex-col bg-background">
      {/* Background Effects */}
      <div className="fixed inset-0 bg-hero-gradient pointer-events-none" />

      {/* Decorative Elements */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div
          className="absolute -top-40 -left-40 w-80 h-80 rounded-full"
          style={{
            background: 'radial-gradient(circle, rgba(29, 185, 84, 0.1) 0%, transparent 70%)',
          }}
        />
        <div
          className="absolute -bottom-40 -right-40 w-96 h-96 rounded-full"
          style={{
            background: 'radial-gradient(circle, rgba(132, 204, 22, 0.08) 0%, transparent 70%)',
          }}
        />
      </div>

      {/* Header with Logo */}
      <header className="relative z-10 p-6">
        <Link
          href="/"
          className="inline-flex items-center gap-3 group"
        >
          <div className="w-10 h-10 rounded-xl overflow-hidden transition-all duration-300 group-hover:scale-105 group-hover:glow-green">
            <Image
              src="/assets/default_podcast_logo.png"
              alt="PodForger Logo"
              width={40}
              height={40}
              className="object-cover"
            />
          </div>
          <span className="text-xl font-semibold" style={{ fontFamily: 'var(--font-clash)' }}>
            PodForger
          </span>
        </Link>
      </header>

      {/* Main Content */}
      <main
        id="main-content"
        role="main"
        tabIndex={-1}
        className="relative z-10 flex-1 flex items-center justify-center px-4 py-8"
      >
        <div className="w-full max-w-md">
          {/* Auth Card */}
          <div className="sonic-card p-8 backdrop-blur-xl">
            {children}
          </div>

          {/* Footer Links */}
          <div className="mt-8 text-center text-sm text-muted-foreground">
            <p>
              By continuing, you agree to our{' '}
              <Link href="/terms" className="text-primary underline hover:no-underline focus:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2">
                Terms of Service
              </Link>{' '}
              and{' '}
              <Link href="/privacy" className="text-primary underline hover:no-underline focus:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2">
                Privacy Policy
              </Link>
            </p>
          </div>
        </div>
      </main>

      {/* Sound Wave Decoration - suppressHydrationWarning for decorative element with computed styles */}
      <div
        className="fixed bottom-0 left-0 right-0 h-1 overflow-hidden opacity-10 pointer-events-none"
        suppressHydrationWarning
      >
        <div className="flex gap-0.5 h-full" suppressHydrationWarning>
          {WAVE_VALUES.map((wave, i) => (
            <div
              key={i}
              className="flex-1 bg-primary rounded-t"
              suppressHydrationWarning
              style={{
                height: `${wave.height}%`,
                opacity: wave.opacity,
              }}
            />
          ))}
        </div>
      </div>
    </div>
  );
}
