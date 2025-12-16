import { FileText, Scale, AlertTriangle, CreditCard, Ban, Shield, ArrowLeft, Users, Globe, Gavel, RefreshCw, Mail } from "lucide-react";
import Link from "next/link";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Terms of Service | PodForger",
  description: "Read the Terms of Service governing your use of PodForger's AI-powered podcast generation platform.",
};

export default function TermsPage() {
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
              <FileText className="w-12 h-12 text-primary" />
            </div>
          </div>
          <h1 className="text-display-lg mb-4" style={{ fontFamily: 'var(--font-clash)' }}>
            Terms of Service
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
                <Scale className="w-5 h-5 text-primary" />
              </div>
              Agreement to Terms
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              Welcome to PodForger. These Terms of Service (&quot;Terms&quot;) govern your access to and use of PodForger&apos;s website, services, and applications (collectively, the &quot;Service&quot;). By accessing or using the Service, you agree to be bound by these Terms.
            </p>
            <p className="text-body-md text-muted-foreground mb-4">
              If you are using the Service on behalf of an organization, you represent and warrant that you have the authority to bind that organization to these Terms.
            </p>
            <div className="p-4 rounded-lg bg-primary/5 border border-primary/20">
              <p className="text-body-md text-foreground font-medium">
                Please read these Terms carefully before using PodForger. If you do not agree to these Terms, you may not access or use the Service.
              </p>
            </div>
          </section>

          {/* Description of Service */}
          <section className="sonic-card p-8 animate-fade-in-up delay-150">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Globe className="w-5 h-5 text-primary" />
              </div>
              Description of Service
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              PodForger is an AI-powered podcast generation platform that enables users to:
            </p>
            <ul className="space-y-2 text-body-md text-muted-foreground">
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary" />
                Create automated podcast episodes from RSS feed content
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary" />
                Generate multi-speaker audio using AI text-to-speech technology
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary" />
                Customize podcast configurations including topics, voices, and schedules
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary" />
                Access and distribute generated podcast content
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary" />
                Subscribe to and listen to podcasts created by other users
              </li>
            </ul>
          </section>

          {/* Account Registration */}
          <section className="sonic-card p-8 animate-fade-in-up delay-200">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Users className="w-5 h-5 text-primary" />
              </div>
              Account Registration
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              To use certain features of the Service, you must create an account. When you create an account, you agree to:
            </p>
            <ul className="space-y-2 text-body-md text-muted-foreground mb-6">
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary" />
                Provide accurate, current, and complete information
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary" />
                Maintain and promptly update your account information
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary" />
                Keep your password secure and confidential
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary" />
                Accept responsibility for all activities under your account
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary" />
                Notify us immediately of any unauthorized access
              </li>
            </ul>
            <p className="text-body-md text-muted-foreground">
              You must be at least 13 years old to create an account. If you are under 18, you must have parental or guardian consent to use the Service.
            </p>
          </section>

          {/* Subscription and Payments */}
          <section className="sonic-card p-8 animate-fade-in-up delay-250">
            <h2 className="text-display-sm mb-6 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <CreditCard className="w-5 h-5 text-primary" />
              </div>
              Subscription and Payments
            </h2>

            <div className="space-y-6">
              <div>
                <h3 className="text-body-lg font-semibold mb-3">Free and Paid Plans</h3>
                <p className="text-body-md text-muted-foreground">
                  PodForger offers both free and paid subscription plans. Free plans have limited features and usage quotas. Paid plans provide additional features and higher usage limits.
                </p>
              </div>

              <div>
                <h3 className="text-body-lg font-semibold mb-3">Billing</h3>
                <ul className="space-y-2 text-body-md text-muted-foreground">
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    Paid subscriptions are billed in advance on a monthly or annual basis
                  </li>
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    All fees are non-refundable except as required by law
                  </li>
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    We may change subscription fees with 30 days&apos; prior notice
                  </li>
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    You are responsible for all applicable taxes
                  </li>
                </ul>
              </div>

              <div>
                <h3 className="text-body-lg font-semibold mb-3">Minute Packages</h3>
                <p className="text-body-md text-muted-foreground">
                  In addition to subscriptions, you may purchase minute packages for additional podcast generation credits. Purchased minutes do not expire and are consumed according to our credit priority system.
                </p>
              </div>

              <div>
                <h3 className="text-body-lg font-semibold mb-3">Cancellation</h3>
                <p className="text-body-md text-muted-foreground">
                  You may cancel your subscription at any time. Cancellation will take effect at the end of your current billing period. You will retain access to paid features until the end of your billing period.
                </p>
              </div>
            </div>
          </section>

          {/* Acceptable Use */}
          <section className="sonic-card p-8 animate-fade-in-up delay-300">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-destructive/10">
                <Ban className="w-5 h-5 text-destructive" />
              </div>
              Acceptable Use Policy
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              You agree not to use the Service to:
            </p>
            <ul className="space-y-2 text-body-md text-muted-foreground">
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-destructive/50" />
                Violate any applicable laws or regulations
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-destructive/50" />
                Infringe on the intellectual property rights of others
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-destructive/50" />
                Create, distribute, or promote harmful, illegal, or offensive content
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-destructive/50" />
                Impersonate any person or entity
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-destructive/50" />
                Spread misinformation or disinformation
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-destructive/50" />
                Attempt to gain unauthorized access to the Service or its systems
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-destructive/50" />
                Interfere with or disrupt the Service or its infrastructure
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-destructive/50" />
                Use automated systems to access the Service without permission
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-destructive/50" />
                Attempt to circumvent usage limits or restrictions
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-destructive/50" />
                Resell or redistribute the Service without authorization
              </li>
            </ul>
          </section>

          {/* Content and Intellectual Property */}
          <section className="sonic-card p-8 animate-fade-in-up delay-350">
            <h2 className="text-display-sm mb-6 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <FileText className="w-5 h-5 text-primary" />
              </div>
              Content and Intellectual Property
            </h2>

            <div className="space-y-6">
              <div>
                <h3 className="text-body-lg font-semibold mb-3">Your Content</h3>
                <p className="text-body-md text-muted-foreground">
                  You retain ownership of content you provide to the Service (RSS feeds, manual scripts, configurations, etc.). By using the Service, you grant us a license to use, process, and display your content solely to provide and improve the Service.
                </p>
              </div>

              <div>
                <h3 className="text-body-lg font-semibold mb-3">Generated Content</h3>
                <p className="text-body-md text-muted-foreground mb-4">
                  Podcast content generated by PodForger using your inputs and configurations is owned by you, subject to the following:
                </p>
                <ul className="space-y-2 text-body-md text-muted-foreground">
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    You are responsible for ensuring you have rights to use the source content (if provided by you)
                  </li>
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    Generated content may not be used to violate copyright or other rights
                  </li>
                  <li className="flex items-center gap-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                    We reserve the right to remove content that violates these Terms
                  </li>
                </ul>
              </div>

              <div>
                <h3 className="text-body-lg font-semibold mb-3">PodForger Intellectual Property</h3>
                <p className="text-body-md text-muted-foreground">
                  The Service, including its design, features, and technology, is owned by PodForger and protected by intellectual property laws. You may not copy, modify, or create derivative works of the Service without our prior written consent.
                </p>
              </div>
            </div>
          </section>

          {/* Third-Party Content */}
          <section className="sonic-card p-8 animate-fade-in-up delay-400">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Globe className="w-5 h-5 text-primary" />
              </div>
              Third-Party Content and Services
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              The Service may process content from third-party RSS feeds and use third-party services:
            </p>
            <ul className="space-y-2 text-body-md text-muted-foreground">
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                We do not endorse or guarantee third-party content accuracy
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                You are responsible for ensuring you have rights to use source content
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                We can use AI services (OpenAI, Anthropic) subject to their terms of service
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                Payment processing is provided by Stripe, subject to their terms
              </li>
            </ul>
          </section>

          {/* Disclaimers */}
          <section className="sonic-card p-8 animate-fade-in-up delay-450">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-warning/10">
                <AlertTriangle className="w-5 h-5 text-warning" />
              </div>
              Disclaimers
            </h2>
            <div className="p-4 rounded-lg bg-warning/5 border border-warning/20 mb-4">
              <p className="text-body-md font-semibold text-foreground">
                THE SERVICE IS PROVIDED &quot;AS IS&quot; AND &quot;AS AVAILABLE&quot; WITHOUT WARRANTIES OF ANY KIND.
              </p>
            </div>
            <p className="text-body-md text-muted-foreground mb-4">
              We disclaim all warranties, express or implied, including:
            </p>
            <ul className="space-y-2 text-body-md text-muted-foreground">
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-warning/50" />
                Warranties of merchantability and fitness for a particular purpose
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-warning/50" />
                Warranties regarding accuracy or reliability of AI-generated content
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-warning/50" />
                Warranties that the Service will be uninterrupted or error-free
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-warning/50" />
                Warranties regarding the accuracy of third-party content
              </li>
            </ul>
          </section>

          {/* Limitation of Liability */}
          <section className="sonic-card p-8 animate-fade-in-up delay-500">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Shield className="w-5 h-5 text-primary" />
              </div>
              Limitation of Liability
            </h2>
            <p className="text-body-md text-muted-foreground mb-4 font-medium">
              TO THE MAXIMUM EXTENT PERMITTED BY LAW:
            </p>
            <ul className="space-y-2 text-body-md text-muted-foreground">
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                PodForger shall not be liable for any indirect, incidental, special, consequential, or punitive damages
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                Our total liability shall not exceed the amount you paid for the Service in the 12 months preceding the claim
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                We are not liable for content accuracy, availability, or third-party actions
              </li>
            </ul>
          </section>

          {/* Indemnification */}
          <section className="sonic-card p-8 animate-fade-in-up delay-550">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Shield className="w-5 h-5 text-primary" />
              </div>
              Indemnification
            </h2>
            <p className="text-body-md text-muted-foreground">
              You agree to indemnify and hold harmless PodForger and its officers, directors, employees, and agents from any claims, damages, losses, or expenses (including reasonable attorneys&apos; fees) arising from your use of the Service, your violation of these Terms, or your violation of any rights of another party.
            </p>
          </section>

          {/* Termination */}
          <section className="sonic-card p-8 animate-fade-in-up delay-600">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Ban className="w-5 h-5 text-primary" />
              </div>
              Termination
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              We may terminate or suspend your access to the Service:
            </p>
            <ul className="space-y-2 text-body-md text-muted-foreground mb-4">
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                For violation of these Terms
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                For fraudulent or illegal activity
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                For non-payment of fees
              </li>
              <li className="flex items-center gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50" />
                At our discretion, with reasonable notice
              </li>
            </ul>
            <p className="text-body-md text-muted-foreground">
              Upon termination, your right to use the Service will immediately cease. Provisions that by their nature should survive termination will survive.
            </p>
          </section>

          {/* Dispute Resolution */}
          <section className="sonic-card p-8 animate-fade-in-up delay-650">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Gavel className="w-5 h-5 text-primary" />
              </div>
              Dispute Resolution
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              Any disputes arising from these Terms or the Service shall be resolved through:
            </p>
            <ol className="space-y-3 text-body-md text-muted-foreground">
              <li className="flex items-start gap-3">
                <span className="flex-shrink-0 w-6 h-6 rounded-full bg-primary/10 text-primary text-sm font-semibold flex items-center justify-center">1</span>
                <span><strong className="text-foreground">Informal Resolution:</strong> First, contact us to attempt informal resolution</span>
              </li>
              <li className="flex items-start gap-3">
                <span className="flex-shrink-0 w-6 h-6 rounded-full bg-primary/10 text-primary text-sm font-semibold flex items-center justify-center">2</span>
                <span><strong className="text-foreground">Binding Arbitration:</strong> If informal resolution fails, disputes will be resolved through binding arbitration</span>
              </li>
              <li className="flex items-start gap-3">
                <span className="flex-shrink-0 w-6 h-6 rounded-full bg-primary/10 text-primary text-sm font-semibold flex items-center justify-center">3</span>
                <span><strong className="text-foreground">Class Action Waiver:</strong> You agree to resolve disputes individually, not as part of a class action</span>
              </li>
            </ol>
          </section>

          {/* Changes to Terms */}
          <section className="sonic-card p-8 animate-fade-in-up delay-700">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <RefreshCw className="w-5 h-5 text-primary" />
              </div>
              Changes to Terms
            </h2>
            <p className="text-body-md text-muted-foreground">
              We may update these Terms from time to time. We will notify you of material changes by posting the new Terms on this page and updating the &quot;Last updated&quot; date. Your continued use of the Service after changes constitute acceptance of the new Terms.
            </p>
          </section>

          {/* General Provisions */}
          <section className="sonic-card p-8 animate-fade-in-up delay-750">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <FileText className="w-5 h-5 text-primary" />
              </div>
              General Provisions
            </h2>
            <ul className="space-y-3 text-body-md text-muted-foreground">
              <li className="flex items-start gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50 mt-2.5" />
                <span><strong className="text-foreground">Entire Agreement:</strong> These Terms constitute the entire agreement between you and PodForger</span>
              </li>
              <li className="flex items-start gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50 mt-2.5" />
                <span><strong className="text-foreground">Severability:</strong> If any provision is found unenforceable, the remaining provisions remain in effect</span>
              </li>
              <li className="flex items-start gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50 mt-2.5" />
                <span><strong className="text-foreground">Waiver:</strong> Failure to enforce any right does not constitute a waiver</span>
              </li>
              <li className="flex items-start gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50 mt-2.5" />
                <span><strong className="text-foreground">Assignment:</strong> You may not assign these Terms without our consent</span>
              </li>
              <li className="flex items-start gap-3">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/50 mt-2.5" />
                <span><strong className="text-foreground">Governing Law:</strong> These Terms are governed by applicable law</span>
              </li>
            </ul>
          </section>

          {/* Contact */}
          <section className="sonic-card p-8 animate-fade-in-up delay-800">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Mail className="w-5 h-5 text-primary" />
              </div>
              Contact Us
            </h2>
            <p className="text-body-md text-muted-foreground mb-6">
              If you have any questions about these Terms of Service, please contact us:
            </p>
            <div className="glass-elevated rounded-xl p-6 space-y-3">
              <p className="text-body-md text-muted-foreground">
                <strong className="text-foreground">Email:</strong>{" "}
                <a href="mailto:legal@podforger.com" className="text-primary hover:underline">
                  legal@podforger.com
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
          <Link href="/cookies" className="text-muted-foreground hover:text-primary transition-colors">
            Cookie Policy
          </Link>
        </div>
      </main>
    </div>
  );
}
