import { Shield, Eye, Lock, Database, Globe, Mail, ArrowLeft, Users, Clock, MapPin, FileText } from "lucide-react";
import Link from "next/link";
import Image from "next/image";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Privacy Policy | PodForger",
  description: "Learn how PodForger collects, uses, and protects your personal information.",
};

export default function PrivacyPage() {
  const lastUpdated = "December 16, 2025";

  return (
    <div className="min-h-screen bg-background relative">
      {/* Background Effects */}
      <div className="fixed inset-0 bg-hero-gradient pointer-events-none" />
      <div className="fixed inset-0 bg-mesh-gradient opacity-30 pointer-events-none" />

      <main className="container-sonic py-16 relative">
        {/* Hero Section */}
        <div className="text-center mb-16 animate-fade-in-up">
          <div className="flex justify-center mb-6">
            <div className="p-5 rounded-2xl bg-gradient-to-br from-primary/20 to-primary/5 border border-primary/20 glow-green">
              <Shield className="w-12 h-12 text-primary" />
            </div>
          </div>
          <h1 className="text-display-md mb-4" style={{ fontFamily: 'var(--font-clash)' }}>
            Privacy Policy
          </h1>
        </div>

        {/* Content Grid */}
        <div className="max-w-4xl mx-auto space-y-8">
          {/* Introduction */}
          <section className="sonic-card p-8 animate-fade-in-up delay-100">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Eye className="w-5 h-5 text-primary" />
              </div>
              Introduction
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              PodForger is committed to protecting your privacy. This Privacy Policy explains how we collect, use, disclose, and safeguard your information when you use our AI-powered podcast generation platform.
            </p>
            <p className="text-body-md text-muted-foreground">
              By using PodForger, you agree to the collection and use of information in accordance with this policy. If you do not agree with the terms of this privacy policy, please do not access the platform.
            </p>
          </section>

          {/* Information We Collect */}
          <section className="sonic-card p-8 animate-fade-in-up delay-200">
            <h2 className="text-display-sm mb-6 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Database className="w-5 h-5 text-primary" />
              </div>
              Information We Collect
            </h2>

            <div className="space-y-6">
              <div className="p-4 rounded-xl bg-secondary/50 border border-border">
                <h3 className="text-lg font-semibold mb-3 flex items-center gap-2" style={{ fontFamily: 'var(--font-clash)' }}>
                  <span className="w-2 h-2 rounded-full bg-primary" />
                  Personal Information
                </h3>
                <p className="text-body-sm text-muted-foreground mb-3">
                  When you create an account or use our services, we may collect:
                </p>
                <ul className="grid gap-2 text-body-sm text-muted-foreground">
                  <li className="flex items-center gap-2"><span className="w-1.5 h-1.5 rounded-full bg-primary/50" /> Name and email address</li>
                  <li className="flex items-center gap-2"><span className="w-1.5 h-1.5 rounded-full bg-primary/50" /> Account credentials (encrypted password)</li>
                  <li className="flex items-center gap-2"><span className="w-1.5 h-1.5 rounded-full bg-primary/50" /> Profile information and preferences</li>
                  <li className="flex items-center gap-2"><span className="w-1.5 h-1.5 rounded-full bg-primary/50" /> Payment information (processed securely via Stripe)</li>
                  <li className="flex items-center gap-2"><span className="w-1.5 h-1.5 rounded-full bg-primary/50" /> Communication preferences</li>
                </ul>
              </div>

              <div className="p-4 rounded-xl bg-secondary/50 border border-border">
                <h3 className="text-lg font-semibold mb-3 flex items-center gap-2" style={{ fontFamily: 'var(--font-clash)' }}>
                  <span className="w-2 h-2 rounded-full bg-primary" />
                  Usage Information
                </h3>
                <p className="text-body-sm text-muted-foreground mb-3">
                  We automatically collect certain information when you use PodForger:
                </p>
                <ul className="grid gap-2 text-body-sm text-muted-foreground">
                  <li className="flex items-center gap-2"><span className="w-1.5 h-1.5 rounded-full bg-primary/50" /> Device and browser information</li>
                  <li className="flex items-center gap-2"><span className="w-1.5 h-1.5 rounded-full bg-primary/50" /> Usage patterns and feature interactions</li>
                  <li className="flex items-center gap-2"><span className="w-1.5 h-1.5 rounded-full bg-primary/50" /> Podcast creation and listening history</li>
                  <li className="flex items-center gap-2"><span className="w-1.5 h-1.5 rounded-full bg-primary/50" /> RSS feed URLs retreived for the podcasts</li>
                </ul>
              </div>

              <div className="p-4 rounded-xl bg-secondary/50 border border-border">
                <h3 className="text-lg font-semibold mb-3 flex items-center gap-2" style={{ fontFamily: 'var(--font-clash)' }}>
                  <span className="w-2 h-2 rounded-full bg-primary" />
                  Content Information
                </h3>
                <p className="text-body-sm text-muted-foreground mb-3">
                  To provide our podcast generation services, we process:
                </p>
                <ul className="grid gap-2 text-body-sm text-muted-foreground">
                  <li className="flex items-center gap-2"><span className="w-1.5 h-1.5 rounded-full bg-primary/50" /> Podcast configurations (topics, casters, preferences)</li>
                  <li className="flex items-center gap-2"><span className="w-1.5 h-1.5 rounded-full bg-primary/50" /> Generated podcast scripts and audio files</li>
                  <li className="flex items-center gap-2"><span className="w-1.5 h-1.5 rounded-full bg-primary/50" /> Custom prompts and content preferences</li>
                </ul>
              </div>
            </div>
          </section>

          {/* How We Use Your Information */}
          <section className="sonic-card p-8 animate-fade-in-up delay-300">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Globe className="w-5 h-5 text-primary" />
              </div>
              How We Use Your Information
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              We use the information we collect to:
            </p>
            <ul className="grid gap-3 text-body-md text-muted-foreground">
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Provide, maintain, and improve our podcast generation services
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Process your transactions and manage your subscription
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Send you important updates about your account and our services
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Respond to your inquiries and provide customer support
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Personalize your experience and content recommendations
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Analyze usage patterns to improve our platform
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Detect, prevent, and address technical issues or security threats
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Comply with legal obligations
              </li>
            </ul>
          </section>

          {/* Data Security */}
          <section className="sonic-card p-8 animate-fade-in-up">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Lock className="w-5 h-5 text-primary" />
              </div>
              Data Security
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              We implement industry-standard security measures to protect your information:
            </p>
            <ul className="grid gap-3 text-body-md text-muted-foreground mb-4">
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Encryption of data in transit (TLS/SSL) and at rest
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Secure authentication with httpOnly cookies and JWT tokens
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Regular security audits and vulnerability assessments
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Access controls and authentication requirements
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Secure payment processing via Stripe (PCI-DSS compliant)
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Regular backups and disaster recovery procedures
              </li>
            </ul>
            <p className="text-body-sm text-muted-foreground p-4 rounded-xl bg-secondary/50 border border-border">
              While we strive to protect your personal information, no method of transmission over the Internet or electronic storage is 100% secure. We cannot guarantee absolute security.
            </p>
          </section>

          {/* Data Sharing */}
          <section className="sonic-card p-8 animate-fade-in-up">
            <h2 className="text-display-sm mb-4" style={{ fontFamily: 'var(--font-clash)' }}>
              Data Sharing and Third Parties
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              We do not sell your personal information. We may share your information with:
            </p>
            <div className="space-y-3">
              {[
                { title: 'Service Providers', desc: 'Third-party vendors who help us operate our platform (e.g., cloud hosting, payment processing, email services)' },
                { title: 'AI Service Providers', desc: 'Language model providers (OpenAI, Anthropic) to generate podcast content. We minimize data shared and do not include personal information in AI prompts. Currently all prompts are executed only on Podforger systems and we dont use external LLM providers.' },
                { title: 'Legal Requirements', desc: 'When required by law, court order, or government request' },
                { title: 'Business Transfers', desc: 'In connection with a merger, acquisition, or sale of assets' },
                { title: 'With Your Consent', desc: 'When you explicitly agree to share your information' },
              ].map((item) => (
                <div key={item.title} className="p-4 rounded-xl bg-secondary/50 border border-border">
                  <span className="font-semibold text-foreground">{item.title}:</span>{' '}
                  <span className="text-muted-foreground">{item.desc}</span>
                </div>
              ))}
            </div>
          </section>

          {/* Your Rights */}
          <section className="sonic-card p-8 animate-fade-in-up">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Users className="w-5 h-5 text-primary" />
              </div>
              Your Rights and Choices
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              Depending on your location, you may have the following rights:
            </p>
            <div className="grid sm:grid-cols-2 gap-3 mb-4">
              {[
                { title: 'Access', desc: 'Request a copy of your personal information' },
                { title: 'Correction', desc: 'Update or correct inaccurate information' },
                { title: 'Deletion', desc: 'Request deletion of your personal information' },
                { title: 'Portability', desc: 'Receive your data in a structured format' },
                { title: 'Opt-out', desc: 'Unsubscribe from marketing communications' },
                { title: 'Restriction', desc: 'Request we limit how we use your data' },
              ].map((item) => (
                <div key={item.title} className="p-3 rounded-lg bg-secondary/50 border border-border">
                  <span className="font-semibold text-primary">{item.title}:</span>{' '}
                  <span className="text-muted-foreground text-sm">{item.desc}</span>
                </div>
              ))}
            </div>
            <p className="text-body-md text-muted-foreground">
              To exercise these rights, please contact us at{" "}
              <a href="mailto:privacy@podforger.com" className="text-primary hover:underline font-medium">
                privacy@podforger.com
              </a>
            </p>
          </section>

          {/* Data Retention */}
          <section className="sonic-card p-8 animate-fade-in-up">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Clock className="w-5 h-5 text-primary" />
              </div>
              Data Retention
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              We retain your information for as long as necessary to:
            </p>
            <ul className="grid gap-3 text-body-md text-muted-foreground mb-4">
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Provide our services to you
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Comply with legal and regulatory requirements
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                Resolve disputes and enforce our agreements
              </li>
            </ul>
            <p className="text-body-sm text-muted-foreground p-4 rounded-xl bg-secondary/50 border border-border">
              When you delete your account, we will delete or anonymize your personal information within 30 days, except where we are required to retain certain information for legal purposes.
            </p>
          </section>

          {/* Children's Privacy */}
          <section className="sonic-card p-8 animate-fade-in-up">
            <h2 className="text-display-sm mb-4" style={{ fontFamily: 'var(--font-clash)' }}>
              Children&apos;s Privacy
            </h2>
            <p className="text-body-md text-muted-foreground">
              PodForger is not intended for children under 13 years of age. We do not knowingly collect personal information from children under 13. If you are a parent or guardian and believe your child has provided us with personal information, please contact us immediately at{" "}
              <a href="mailto:privacy@podforger.com" className="text-primary hover:underline font-medium">
                privacy@podforger.com
              </a>
            </p>
          </section>

          {/* International Transfers */}
          <section className="sonic-card p-8 animate-fade-in-up">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <MapPin className="w-5 h-5 text-primary" />
              </div>
              International Data Transfers
            </h2>
            <p className="text-body-md text-muted-foreground">
              Your information may be transferred to and processed in countries other than your country of residence. These countries may have different data protection laws. We take appropriate safeguards to ensure your information remains protected in accordance with this Privacy Policy.
            </p>
          </section>

          {/* Changes to Policy */}
          <section className="sonic-card p-8 animate-fade-in-up">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <FileText className="w-5 h-5 text-primary" />
              </div>
              Changes to This Policy
            </h2>
            <p className="text-body-md text-muted-foreground">
              We may update this Privacy Policy from time to time. We will notify you of any material changes by posting the new Privacy Policy on this page and updating the &quot;Last updated&quot; date. We encourage you to review this Privacy Policy periodically for any changes.
            </p>
          </section>

          {/* Contact */}
          <section className="sonic-card p-8 animate-fade-in-up border-primary/30">
            <h2 className="text-display-sm mb-4 flex items-center gap-3" style={{ fontFamily: 'var(--font-clash)' }}>
              <div className="p-2 rounded-lg bg-primary/10">
                <Mail className="w-5 h-5 text-primary" />
              </div>
              Contact Us
            </h2>
            <p className="text-body-md text-muted-foreground mb-4">
              If you have any questions about this Privacy Policy or our data practices, please contact us:
            </p>
            <div className="p-4 rounded-xl bg-gradient-to-br from-primary/10 to-primary/5 border border-primary/20">
              <p className="text-body-md">
                <span className="font-semibold text-foreground">Email:</span>{" "}
                <a href="mailto:privacy@podforger.com" className="text-primary hover:underline">
                  privacy@podforger.com
                </a>
              </p>
              <p className="text-body-md mt-2">
                <span className="font-semibold text-foreground">General Inquiries:</span>{" "}
                <a href="mailto:info@podforger.com" className="text-primary hover:underline">
                  info@podforger.com
                </a>
              </p>
            </div>
          </section>
        </div>

        {/* Footer Navigation */}
        <div className="mt-16 pt-8 border-t border-border/50 flex flex-wrap gap-4 justify-center text-sm">
          <Link href="/" className="text-muted-foreground hover:text-primary transition-colors">
            Home
          </Link>
          <span className="text-border">|</span>
          <Link href="/terms" className="text-muted-foreground hover:text-primary transition-colors">
            Terms of Service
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
