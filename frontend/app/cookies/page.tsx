import { Cookie, Settings, BarChart3, Shield, ToggleRight, ArrowLeft, Mail, Globe, Info } from "lucide-react";
import Link from "next/link";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Cookie Policy | PodForger",
  description: "Learn about how PodForger uses cookies and similar technologies to improve your experience.",
};

export default function CookiesPage() {
  const lastUpdated = "December 16, 2025";

  return (
    <div className="min-h-screen bg-background">
      {/* Background Effects */}
      <div className="fixed inset-0 bg-hero-gradient pointer-events-none" />
      <div className="fixed inset-0 bg-mesh-gradient opacity-30 pointer-events-none" />

      <main className="relative z-10 container-sonic section-padding">
        {/* Hero Section */}
        <div className="text-center mb-16 animate-fade-in-up">
          <div className="flex justify-center mb-8">
            <div className="p-5 rounded-2xl bg-gradient-to-br from-primary/20 to-primary/5 border border-primary/20 glow-green">
              <Cookie className="w-12 h-12 text-primary" />
            </div>
          </div>
          <h1 className="text-display-lg mb-4" style={{ fontFamily: 'var(--font-clash)' }}>
            Cookie Policy
          </h1>
          <p className="text-body-lg text-muted-foreground">
            Last updated: {lastUpdated}
          </p>
        </div>

        {/* Content */}
        <div className="max-w-4xl mx-auto space-y-8">
          {/* Introduction */}
          <section className="sonic-card p-8 animate-fade-in-up delay-100">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Cookie className="w-5 h-5 text-primary" />
              </div>
              What Are Cookies?
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              Cookies are small text files that are stored on your device (computer, tablet, or mobile) when you visit a website. They help websites remember your preferences, keep you logged in, and understand how you use the site.
            </p>
            <p className="text-body-md text-muted-foreground">
              This Cookie Policy explains how PodForger uses cookies and similar technologies when you visit our website or use our services.
            </p>
          </section>

          {/* Types of Cookies */}
          <section className="sonic-card p-8 animate-fade-in-up delay-150">
            <h2 className="text-display-sm mb-6 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Settings className="w-5 h-5 text-primary" />
              </div>
              Types of Cookies We Use
            </h2>

            {/* Essential Cookies */}
            <div className="mb-8">
              <h3 className="text-body-lg font-semibold mb-3 flex items-center gap-2">
                <span className="inline-block w-3 h-3 bg-green-500 rounded-full"></span>
                Essential Cookies (Required)
              </h3>
              <p className="text-body-md text-muted-foreground mb-4">
                These cookies are necessary for the website to function properly. They enable core functionality such as security, authentication, and session management. You cannot opt out of these cookies.
              </p>
              <div className="glass-elevated rounded-xl p-4 overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left">
                      <th className="pb-3 font-semibold text-foreground">Cookie</th>
                      <th className="pb-3 font-semibold text-foreground">Purpose</th>
                      <th className="pb-3 font-semibold text-foreground">Duration</th>
                    </tr>
                  </thead>
                  <tbody className="text-muted-foreground">
                    <tr className="border-t border-border/30">
                      <td className="py-3 pr-4 font-mono text-xs text-primary">next-auth.session-token</td>
                      <td className="py-3 pr-4">Maintains your login session</td>
                      <td className="py-3">30 days</td>
                    </tr>
                    <tr className="border-t border-border/30">
                      <td className="py-3 pr-4 font-mono text-xs text-primary">next-auth.csrf-token</td>
                      <td className="py-3 pr-4">Prevents cross-site request forgery</td>
                      <td className="py-3">Session</td>
                    </tr>
                    <tr className="border-t border-border/30">
                      <td className="py-3 pr-4 font-mono text-xs text-primary">next-auth.callback-url</td>
                      <td className="py-3 pr-4">Stores redirect URL after login</td>
                      <td className="py-3">Session</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            {/* Functional Cookies */}
            <div className="mb-8">
              <h3 className="text-body-lg font-semibold mb-3 flex items-center gap-2">
                <span className="inline-block w-3 h-3 bg-blue-500 rounded-full"></span>
                Functional Cookies
              </h3>
              <p className="text-body-md text-muted-foreground mb-4">
                These cookies enable enhanced functionality and personalization. They remember your preferences and settings to provide a better experience.
              </p>
              <div className="glass-elevated rounded-xl p-4 overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left">
                      <th className="pb-3 font-semibold text-foreground">Cookie</th>
                      <th className="pb-3 font-semibold text-foreground">Purpose</th>
                      <th className="pb-3 font-semibold text-foreground">Duration</th>
                    </tr>
                  </thead>
                  <tbody className="text-muted-foreground">
                    <tr className="border-t border-border/30">
                      <td className="py-3 pr-4 font-mono text-xs text-primary">theme</td>
                      <td className="py-3 pr-4">Stores your light/dark mode preference</td>
                      <td className="py-3">1 year</td>
                    </tr>
                    <tr className="border-t border-border/30">
                      <td className="py-3 pr-4 font-mono text-xs text-primary">locale</td>
                      <td className="py-3 pr-4">Remembers your language preference</td>
                      <td className="py-3">1 year</td>
                    </tr>
                    <tr className="border-t border-border/30">
                      <td className="py-3 pr-4 font-mono text-xs text-primary">audio-volume</td>
                      <td className="py-3 pr-4">Saves your audio player volume setting</td>
                      <td className="py-3">1 year</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            {/* Analytics Cookies */}
            <div className="mb-8">
              <h3 className="text-body-lg font-semibold mb-3 flex items-center gap-2">
                <span className="inline-block w-3 h-3 bg-yellow-500 rounded-full"></span>
                Analytics Cookies
              </h3>
              <p className="text-body-md text-muted-foreground mb-4">
                These cookies help us understand how visitors interact with our website. They collect information anonymously to help us improve our services.
              </p>
              <div className="glass-elevated rounded-xl p-4 overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left">
                      <th className="pb-3 font-semibold text-foreground">Cookie</th>
                      <th className="pb-3 font-semibold text-foreground">Purpose</th>
                      <th className="pb-3 font-semibold text-foreground">Duration</th>
                    </tr>
                  </thead>
                  <tbody className="text-muted-foreground">
                    <tr className="border-t border-border/30">
                      <td className="py-3 pr-4 font-mono text-xs text-primary">_ga</td>
                      <td className="py-3 pr-4">Google Analytics - distinguishes users</td>
                      <td className="py-3">2 years</td>
                    </tr>
                    <tr className="border-t border-border/30">
                      <td className="py-3 pr-4 font-mono text-xs text-primary">_gid</td>
                      <td className="py-3 pr-4">Google Analytics - distinguishes users</td>
                      <td className="py-3">24 hours</td>
                    </tr>
                    <tr className="border-t border-border/30">
                      <td className="py-3 pr-4 font-mono text-xs text-primary">_gat</td>
                      <td className="py-3 pr-4">Google Analytics - throttle request rate</td>
                      <td className="py-3">1 minute</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            {/* Marketing Cookies */}
            <div>
              <h3 className="text-body-lg font-semibold mb-3 flex items-center gap-2">
                <span className="inline-block w-3 h-3 bg-purple-500 rounded-full"></span>
                Marketing Cookies
              </h3>
              <p className="text-body-md text-muted-foreground mb-4">
                These cookies are used to track visitors across websites to display relevant advertisements. We currently minimize the use of marketing cookies.
              </p>
              <div className="glass-elevated rounded-xl p-4">
                <p className="text-body-md text-muted-foreground italic">
                  We do not currently use marketing or advertising cookies. If this changes, we will update this policy accordingly.
                </p>
              </div>
            </div>
          </section>

          {/* Third-Party Cookies */}
          <section className="sonic-card p-8 animate-fade-in-up delay-200">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <BarChart3 className="w-5 h-5 text-primary" />
              </div>
              Third-Party Cookies
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              Some cookies on our website are set by third-party services we use:
            </p>
            <ul className="space-y-4 text-body-md text-muted-foreground">
              <li className="flex items-start gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary mt-2.5" />
                <span>
                  <strong className="text-foreground">Stripe:</strong> For secure payment processing. Stripe sets cookies to prevent fraud and process payments securely.{" "}
                  <a href="https://stripe.com/privacy" className="text-primary hover:underline" target="_blank" rel="noopener noreferrer">
                    View Stripe&apos;s Privacy Policy
                  </a>
                </span>
              </li>
              <li className="flex items-start gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary mt-2.5" />
                <span>
                  <strong className="text-foreground">Google:</strong> For authentication (Google Sign-In) and analytics. Google may set cookies when you use Google Sign-In.{" "}
                  <a href="https://policies.google.com/privacy" className="text-primary hover:underline" target="_blank" rel="noopener noreferrer">
                    View Google&apos;s Privacy Policy
                  </a>
                </span>
              </li>
            </ul>
          </section>

          {/* Managing Cookies */}
          <section className="sonic-card p-8 animate-fade-in-up delay-250">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <ToggleRight className="w-5 h-5 text-primary" />
              </div>
              Managing Your Cookie Preferences
            </h2>
            <p className="text-body-md text-muted-foreground mb-6">
              You can control and manage cookies in several ways:
            </p>

            <div className="space-y-6">
              <div>
                <h3 className="text-body-lg font-semibold mb-3">Browser Settings</h3>
                <p className="text-body-md text-muted-foreground mb-4">
                  Most web browsers allow you to control cookies through their settings. You can:
                </p>
                <ul className="space-y-2 text-body-md text-muted-foreground">
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    View cookies stored on your device
                  </li>
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    Delete specific cookies or all cookies
                  </li>
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    Block cookies from specific websites
                  </li>
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    Block all cookies
                  </li>
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    Set your browser to notify you when a cookie is set
                  </li>
                </ul>
              </div>

              <div>
                <h3 className="text-body-lg font-semibold mb-3">Browser-Specific Instructions</h3>
                <ul className="space-y-2 text-body-md">
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    <a href="https://support.google.com/chrome/answer/95647" className="text-primary hover:underline" target="_blank" rel="noopener noreferrer">
                      Google Chrome
                    </a>
                  </li>
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    <a href="https://support.mozilla.org/kb/cookies-information-websites-store-on-your-computer" className="text-primary hover:underline" target="_blank" rel="noopener noreferrer">
                      Mozilla Firefox
                    </a>
                  </li>
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    <a href="https://support.apple.com/guide/safari/manage-cookies-sfri11471" className="text-primary hover:underline" target="_blank" rel="noopener noreferrer">
                      Safari
                    </a>
                  </li>
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    <a href="https://support.microsoft.com/help/17442/windows-internet-explorer-delete-manage-cookies" className="text-primary hover:underline" target="_blank" rel="noopener noreferrer">
                      Microsoft Edge
                    </a>
                  </li>
                </ul>
              </div>
            </div>

            <div className="mt-6 p-4 rounded-xl bg-warning/5 border border-warning/20 flex items-start gap-3">
              <Info className="w-5 h-5 text-warning flex-shrink-0 mt-0.5" />
              <p className="text-body-md text-muted-foreground">
                <strong className="text-foreground">Note:</strong> Disabling essential cookies may prevent you from using certain features of our website, including logging in to your account.
              </p>
            </div>
          </section>

          {/* Similar Technologies */}
          <section className="sonic-card p-8 animate-fade-in-up delay-300">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Globe className="w-5 h-5 text-primary" />
              </div>
              Similar Technologies
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              In addition to cookies, we may use other similar technologies:
            </p>
            <ul className="space-y-4 text-body-md text-muted-foreground">
              <li className="flex items-start gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary mt-2.5" />
                <span>
                  <strong className="text-foreground">Local Storage:</strong> Similar to cookies but stored locally in your browser. We use this to store preferences and cache data for better performance.
                </span>
              </li>
              <li className="flex items-start gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary mt-2.5" />
                <span>
                  <strong className="text-foreground">Session Storage:</strong> Temporary storage that is cleared when you close your browser tab. Used for temporary data during your session.
                </span>
              </li>
            </ul>
          </section>

          {/* Updates to Policy */}
          <section className="sonic-card p-8 animate-fade-in-up delay-350">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Shield className="w-5 h-5 text-primary" />
              </div>
              Updates to This Policy
            </h2>
            <p className="text-body-md text-muted-foreground">
              We may update this Cookie Policy from time to time to reflect changes in our practices or for other operational, legal, or regulatory reasons. We will post any changes on this page and update the &quot;Last updated&quot; date. We encourage you to review this policy periodically.
            </p>
          </section>

          {/* Contact */}
          <section className="sonic-card p-8 animate-fade-in-up delay-400">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Mail className="w-5 h-5 text-primary" />
              </div>
              Contact Us
            </h2>
            <p className="text-body-md text-muted-foreground mb-6">
              If you have any questions about our use of cookies or this Cookie Policy, please contact us:
            </p>
            <div className="glass-elevated rounded-xl p-6 space-y-3">
              <p className="text-body-md text-muted-foreground">
                <strong className="text-foreground">Email:</strong>{" "}
                <a href="mailto:privacy@podforger.com" className="text-primary hover:underline">
                  privacy@podforger.com
                </a>
              </p>
              <p className="text-body-md text-muted-foreground">
                <strong className="text-foreground">General Inquiries:</strong>{" "}
                <a href="mailto:info@podforger.com" className="text-primary hover:underline">
                  info@podforger.com
                </a>
              </p>
            </div>
          </section>
        </div>

        {/* Footer Navigation */}
        <div className="mt-16 pt-8 border-t border-border/50 flex flex-wrap gap-6 justify-center text-sm">
          <Link href="/" className="text-muted-foreground hover:text-primary transition-colors">
            Home
          </Link>
          <span className="text-border">|</span>
          <Link href="/privacy" className="text-muted-foreground hover:text-primary transition-colors">
            Privacy Policy
          </Link>
          <span className="text-border">|</span>
          <Link href="/terms" className="text-muted-foreground hover:text-primary transition-colors">
            Terms of Service
          </Link>
        </div>
      </main>
    </div>
  );
}
