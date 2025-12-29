'use client';

import { useState } from 'react';
import {
  Mail,
  Send,
  MessageSquare,
  User,
  Building2,
  MapPin,
  Clock,
  CheckCircle2,
  AlertCircle,
  Loader2,
  Twitter,
  Github,
  Linkedin,
} from "lucide-react";
import Link from "next/link";

const CONTACT_INFO = [
  {
    icon: Mail,
    label: "General Inquiries",
    value: "info@podforger.com",
    href: "mailto:info@podforger.com",
  },
  {
    icon: Building2,
    label: "Company",
    value: "info@innovation-ways.com",
    href: "mailto:info@innovation-ways.com",
  },
  {
    icon: Clock,
    label: "Response Time",
    value: "Within 24-48 hours",
    href: null,
  },
];

const SOCIAL_LINKS = [
  { icon: Twitter, href: "https://twitter.com/podforger", label: "Twitter" },
  { icon: Github, href: "https://github.com/podforger", label: "GitHub" },
  { icon: Linkedin, href: "https://linkedin.com/company/podforger", label: "LinkedIn" },
];

type FormStatus = 'idle' | 'submitting' | 'success' | 'error';

export default function ContactPage() {
  const [formData, setFormData] = useState({
    name: '',
    email: '',
    subject: '',
    message: '',
  });
  const [status, setStatus] = useState<FormStatus>('idle');
  const [errorMessage, setErrorMessage] = useState('');

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatus('submitting');
    setErrorMessage('');

    // Simulate form submission - in production, this would call an API
    try {
      await new Promise(resolve => setTimeout(resolve, 1500));

      // For now, we'll show success - in production, integrate with email service
      setStatus('success');
      setFormData({ name: '', email: '', subject: '', message: '' });
    } catch {
      setStatus('error');
      setErrorMessage('Something went wrong. Please try again or email us directly.');
    }
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Background Effects */}
      <div className="fixed inset-0 bg-hero-gradient pointer-events-none" />
      <div className="fixed inset-0 bg-mesh-gradient opacity-30 pointer-events-none" />

      <main className="relative z-10 container-sonic section-padding">
        {/* Hero Section */}
        <div className="text-center mb-16 animate-fade-in-up">
          <div className="flex justify-center mb-8">
            <div className="relative">
              <div className="p-6 rounded-2xl bg-gradient-to-br from-primary/20 to-primary/5 border border-primary/20 glow-green">
                <Mail className="w-14 h-14 text-primary" />
              </div>
              {/* Floating accent */}
              <div className="absolute -top-2 -right-2 p-2 rounded-lg bg-gradient-to-br from-lime-500/30 to-lime-500/10 border border-lime-500/20 animate-pulse">
                <MessageSquare className="w-4 h-4 text-lime-400" />
              </div>
            </div>
          </div>
          <h1 className="text-display-lg mb-4" style={{ fontFamily: 'var(--font-clash)' }}>
            Get in <span className="text-gradient">Touch</span>
          </h1>
          <p className="text-body-xl text-muted-foreground max-w-2xl mx-auto">
            Have a question or want to learn more about PodForger? We&apos;d love to hear from you.
          </p>
        </div>

        <div className="max-w-5xl mx-auto">
          <div className="grid lg:grid-cols-5 gap-8">
            {/* Contact Form - Takes 3 columns */}
            <div className="lg:col-span-3">
              <div className="sonic-card p-8 animate-fade-in-up delay-100">
                <div className="flex items-center gap-3 mb-6">
                  <div className="p-2 rounded-lg bg-primary/10">
                    <Send className="w-5 h-5 text-primary" />
                  </div>
                  <h2 className="text-display-sm" style={{ fontFamily: 'var(--font-clash)' }}>
                    Send a Message
                  </h2>
                </div>

                {status === 'success' ? (
                  <div className="text-center py-12">
                    <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-primary/10 mb-4">
                      <CheckCircle2 className="w-8 h-8 text-primary" />
                    </div>
                    <h3 className="text-xl font-semibold mb-2" style={{ fontFamily: 'var(--font-clash)' }}>
                      Message Sent!
                    </h3>
                    <p className="text-muted-foreground mb-6">
                      Thank you for reaching out. We&apos;ll get back to you within 24-48 hours.
                    </p>
                    <button
                      onClick={() => setStatus('idle')}
                      className="inline-flex items-center gap-2 px-6 py-3 rounded-lg bg-secondary border border-border hover:border-primary/30 transition-colors"
                    >
                      Send Another Message
                    </button>
                  </div>
                ) : (
                  <form onSubmit={handleSubmit} className="space-y-6">
                    {/* Name Field */}
                    <div>
                      <label htmlFor="name" className="block text-sm font-medium text-foreground mb-2">
                        Your Name
                      </label>
                      <div className="relative">
                        <User className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-muted-foreground pointer-events-none" />
                        <input
                          type="text"
                          id="name"
                          name="name"
                          value={formData.name}
                          onChange={handleChange}
                          required
                          placeholder="John Doe"
                          className="w-full pl-12 pr-4 py-3 rounded-xl bg-secondary/50 border border-border focus:border-primary/50 focus:ring-2 focus:ring-primary/20 transition-all outline-none placeholder:text-muted-foreground/50"
                        />
                      </div>
                    </div>

                    {/* Email Field */}
                    <div>
                      <label htmlFor="email" className="block text-sm font-medium text-foreground mb-2">
                        Email Address
                      </label>
                      <div className="relative">
                        <Mail className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-muted-foreground pointer-events-none" />
                        <input
                          type="email"
                          id="email"
                          name="email"
                          value={formData.email}
                          onChange={handleChange}
                          required
                          placeholder="john@example.com"
                          className="w-full pl-12 pr-4 py-3 rounded-xl bg-secondary/50 border border-border focus:border-primary/50 focus:ring-2 focus:ring-primary/20 transition-all outline-none placeholder:text-muted-foreground/50"
                        />
                      </div>
                    </div>

                    {/* Subject Field */}
                    <div>
                      <label htmlFor="subject" className="block text-sm font-medium text-foreground mb-2">
                        Subject
                      </label>
                      <select
                        id="subject"
                        name="subject"
                        value={formData.subject}
                        onChange={handleChange}
                        required
                        className="w-full px-4 py-3 rounded-xl bg-secondary/50 border border-border focus:border-primary/50 focus:ring-2 focus:ring-primary/20 transition-all outline-none appearance-none cursor-pointer"
                      >
                        <option value="">Select a topic...</option>
                        <option value="general">General Inquiry</option>
                        <option value="support">Technical Support</option>
                        <option value="billing">Billing Question</option>
                        <option value="partnership">Partnership Opportunity</option>
                        <option value="feedback">Product Feedback</option>
                        <option value="other">Other</option>
                      </select>
                    </div>

                    {/* Message Field */}
                    <div>
                      <label htmlFor="message" className="block text-sm font-medium text-foreground mb-2">
                        Message
                      </label>
                      <textarea
                        id="message"
                        name="message"
                        value={formData.message}
                        onChange={handleChange}
                        required
                        rows={5}
                        placeholder="Tell us how we can help..."
                        className="w-full px-4 py-3 rounded-xl bg-secondary/50 border border-border focus:border-primary/50 focus:ring-2 focus:ring-primary/20 transition-all outline-none placeholder:text-muted-foreground/50 resize-none"
                      />
                    </div>

                    {/* Error Message */}
                    {status === 'error' && (
                      <div className="flex items-center gap-3 p-4 rounded-xl bg-destructive/10 border border-destructive/20 text-destructive">
                        <AlertCircle className="w-5 h-5 flex-shrink-0" />
                        <p className="text-sm">{errorMessage}</p>
                      </div>
                    )}

                    {/* Submit Button */}
                    <button
                      type="submit"
                      disabled={status === 'submitting'}
                      className="w-full flex items-center justify-center gap-2 px-8 py-4 rounded-xl bg-primary text-primary-foreground font-semibold hover:bg-primary/90 disabled:opacity-70 disabled:cursor-not-allowed transition-all hover:scale-[1.02] active:scale-[0.98]"
                    >
                      {status === 'submitting' ? (
                        <>
                          <Loader2 className="w-5 h-5 animate-spin" />
                          Sending...
                        </>
                      ) : (
                        <>
                          <Send className="w-5 h-5" />
                          Send Message
                        </>
                      )}
                    </button>
                  </form>
                )}
              </div>
            </div>

            {/* Contact Info Sidebar - Takes 2 columns */}
            <div className="lg:col-span-2 space-y-6">
              {/* Contact Methods */}
              <div className="sonic-card p-6 animate-fade-in-up delay-200">
                <h3 className="text-lg font-semibold mb-4" style={{ fontFamily: 'var(--font-clash)' }}>
                  Other Ways to Reach Us
                </h3>
                <div className="space-y-4">
                  {CONTACT_INFO.map((item) => {
                    const Icon = item.icon;
                    const content = (
                      <div className="flex items-start gap-3 p-3 rounded-xl bg-secondary/50 border border-border hover:border-primary/30 transition-colors group">
                        <div className="p-2 rounded-lg bg-primary/10 group-hover:bg-primary/20 transition-colors">
                          <Icon className="w-4 h-4 text-primary" />
                        </div>
                        <div>
                          <p className="text-xs text-muted-foreground mb-0.5">{item.label}</p>
                          <p className="text-sm font-medium text-foreground">{item.value}</p>
                        </div>
                      </div>
                    );

                    return item.href ? (
                      <a key={item.label} href={item.href} className="block">
                        {content}
                      </a>
                    ) : (
                      <div key={item.label}>{content}</div>
                    );
                  })}
                </div>
              </div>

              {/* Location */}
              <div className="sonic-card p-6 animate-fade-in-up delay-300">
                <div className="flex items-center gap-3 mb-4">
                  <div className="p-2 rounded-lg bg-primary/10">
                    <MapPin className="w-4 h-4 text-primary" />
                  </div>
                  <h3 className="text-lg font-semibold" style={{ fontFamily: 'var(--font-clash)' }}>
                    Location
                  </h3>
                </div>
                <p className="text-muted-foreground text-sm">
                  PodForger is a product of Innovation-Ways, operating remotely with a distributed team
                  focused on delivering the best AI-powered podcast experience.
                </p>
              </div>

              {/* Social Links */}
              <div className="sonic-card p-6 animate-fade-in-up delay-400">
                <h3 className="text-lg font-semibold mb-4" style={{ fontFamily: 'var(--font-clash)' }}>
                  Follow Us
                </h3>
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
                        className="flex items-center justify-center w-12 h-12 rounded-xl bg-secondary/50 border border-border hover:border-primary/30 hover:bg-primary/10 transition-all hover:scale-105"
                      >
                        <Icon className="w-5 h-5 text-muted-foreground hover:text-primary transition-colors" />
                      </a>
                    );
                  })}
                </div>
              </div>

              {/* FAQ Hint */}
              <div className="sonic-card p-6 bg-gradient-to-br from-primary/10 via-transparent to-lime-500/5 border-primary/20 animate-fade-in-up delay-500">
                <h3 className="text-lg font-semibold mb-2" style={{ fontFamily: 'var(--font-clash)' }}>
                  Need Quick Answers?
                </h3>
                <p className="text-sm text-muted-foreground mb-4">
                  Check out our documentation or browse frequently asked questions.
                </p>
                <Link
                  href="/#faq"
                  className="inline-flex items-center gap-2 text-sm text-primary hover:text-primary/80 transition-colors font-medium"
                >
                  View FAQ
                  <span className="text-xs">→</span>
                </Link>
              </div>
            </div>
          </div>
        </div>

        {/* Footer Navigation */}
        <div className="mt-16 pt-8 border-t border-border/50 flex flex-wrap gap-6 justify-center text-sm">
          <Link href="/" className="text-muted-foreground hover:text-primary transition-colors">
            Home
          </Link>
          <span className="text-border">|</span>
          <Link href="/about" className="text-muted-foreground hover:text-primary transition-colors">
            About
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
