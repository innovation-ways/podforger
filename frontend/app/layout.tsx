import type { Metadata } from 'next';
import './globals.css';
import { ThemeProvider } from '@/lib/providers/ThemeProvider';
import { QueryProvider } from '@/lib/providers/QueryProvider';
import { ThemeSynchronizer } from '@/components/providers/ThemeSynchronizer';
import { ConditionalHeader } from '@/components/layout/ConditionalHeader';
import { Toaster } from 'sonner';
import { AuthProviders } from './providers';

export const metadata: Metadata = {
  title: 'PodForger - AI-Powered Podcast Studio',
  description: 'Transform RSS feeds into engaging multi-speaker podcasts with AI. No recording, no editing—just pure audio magic.',
  keywords: ['podcast', 'AI', 'podcast generation', 'RSS', 'audio', 'text-to-speech'],
  authors: [{ name: 'PodForger' }],
  openGraph: {
    title: 'PodForger - AI-Powered Podcast Studio',
    description: 'Transform RSS feeds into engaging multi-speaker podcasts with AI.',
    type: 'website',
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        {/* Load fonts via link tags to avoid @import conflicts with MUI/emotion in React-Admin */}
        <link
          href="https://api.fontshare.com/v2/css?f[]=clash-display@400,500,600,700&f[]=satoshi@300,400,500,700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="antialiased">
        {/* Skip to main content link for keyboard navigation accessibility */}
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:fixed focus:top-4 focus:left-4 focus:z-[9999] focus:px-4 focus:py-2 focus:bg-primary focus:text-primary-foreground focus:rounded-lg focus:outline-none focus:ring-2 focus:ring-primary focus:shadow-lg"
        >
          Skip to main content
        </a>

        <AuthProviders>
          <ThemeProvider
            attribute="class"
            defaultTheme="dark"
            enableSystem
            disableTransitionOnChange={false}
          >
            <QueryProvider>
              <ThemeSynchronizer />
              <ConditionalHeader />
              {children}
              <Toaster
                position="bottom-right"
                toastOptions={{
                  className: 'glass',
                  style: {
                    background: 'var(--card)',
                    border: '1px solid var(--border)',
                    color: 'var(--foreground)',
                  },
                }}
              />
            </QueryProvider>
          </ThemeProvider>
        </AuthProviders>
      </body>
    </html>
  );
}
