import {
  Mic2,
  Sparkles,
  Rss,
  Brain,
  FileAudio,
  Volume2,
  Users,
  Code2,
  Globe,
  Lightbulb,
  ArrowRight
} from "lucide-react";
import Link from "next/link";
import Image from "next/image";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "About | PodForger",
  description: "Learn how PodForger transforms news into engaging, personalized AI-powered podcasts. Our mission, technology, and team.",
};

const PIPELINE_STEPS = [
  {
    icon: Rss,
    title: "RSS Collection",
    description: "We aggregate content from chosen RSS feeds and news sources according to your preferences",
    color: "from-emerald-500/20 to-emerald-500/5",
  },
  {
    icon: Brain,
    title: "AI Curation",
    description: "Advanced LLMs analyze, classify, and select the most relevant stories for you",
    color: "from-primary/20 to-primary/5",
  },
  {
    icon: FileAudio,
    title: "Script Generation",
    description: "Natural conversational scripts are crafted with multiple speaker perspectives",
    color: "from-lime-500/20 to-lime-500/5",
  },
  {
    icon: Volume2,
    title: "TTS Synthesis",
    description: "State-of-the-art voice synthesis brings scripts to life with realistic voices",
    color: "from-teal-500/20 to-teal-500/5",
  },
];

const TECH_STACK = [
  { name: "FastAPI", description: "High-performance async backend" },
  { name: "Next.js 16", description: "React 19 with App Router" },
  { name: "PostgreSQL", description: "Reliable data persistence" },
  { name: "Custom TTS", description: "GPU-accelerated voice synthesis" },
];

export default function AboutPage() {
  return (
    <div className="min-h-screen bg-background">
      {/* Background Effects */}
      <div className="fixed inset-0 bg-hero-gradient pointer-events-none" />
      <div className="fixed inset-0 bg-mesh-gradient opacity-30 pointer-events-none" />

      <main className="relative z-10 container-sonic section-padding">
        {/* Hero Section */}
        <div className="text-center mb-20 animate-fade-in-up">
          <div className="flex justify-center mb-8">
            <div className="relative">
              <div className="p-6 rounded-2xl bg-gradient-to-br from-primary/20 to-primary/5 border border-primary/20 glow-green">
                <Mic2 className="w-14 h-14 text-primary" />
              </div>
              {/* Floating accent elements */}
              <div className="absolute -top-2 -right-2 p-2 rounded-lg bg-gradient-to-br from-lime-500/30 to-lime-500/10 border border-lime-500/20 animate-pulse">
                <Sparkles className="w-4 h-4 text-lime-400" />
              </div>
            </div>
          </div>
          <h1 className="text-display-lg mb-6" style={{ fontFamily: 'var(--font-clash)' }}>
            About <span className="text-gradient">PodForger</span>
          </h1>
          <p className="text-body-xl text-muted-foreground max-w-2xl mx-auto">
            Transforming how you consume news through the power of AI-generated podcasts
          </p>
        </div>

        <div className="max-w-5xl mx-auto space-y-12">
          {/* Mission Section */}
          <section className="sonic-card p-8 md:p-10 animate-fade-in-up delay-100">
            <div className="flex flex-col md:flex-row gap-8 items-start">
              <div className="flex-shrink-0">
                <div className="p-4 rounded-xl bg-gradient-to-br from-primary/20 to-primary/5 border border-primary/20">
                  <Lightbulb className="w-8 h-8 text-primary" />
                </div>
              </div>
              <div>
                <h2 className="text-display-sm mb-4" style={{ fontFamily: 'var(--font-clash)' }}>
                  Our Mission
                </h2>
                <p className="text-body-lg text-muted-foreground mb-4">
                  In a world overflowing with information, staying informed can feel overwhelming.
                  PodForger was created to solve this problem by transforming news feeds into
                  engaging, personalized podcast episodes that you can listen to anywhere.
                </p>
                <p className="text-body-md text-muted-foreground">
                  We believe that everyone deserves access to well-curated, digestible news content.
                  Our AI-powered platform does the heavy lifting—gathering, analyzing, and converting
                  news into natural conversations—so you can stay informed without the endless scrolling.
                </p>
              </div>
            </div>
          </section>

          {/* How It Works Section */}
          <section className="animate-fade-in-up delay-200">
            <div className="text-center mb-10">
              <h2 className="text-display-sm mb-4" style={{ fontFamily: 'var(--font-clash)' }}>
                How It Works
              </h2>
              <p className="text-body-lg text-muted-foreground max-w-2xl mx-auto">
                Our intelligent pipeline transforms raw news into polished audio content
              </p>
            </div>

            <div className="grid md:grid-cols-2 gap-6">
              {PIPELINE_STEPS.map((step, index) => {
                const Icon = step.icon;
                return (
                  <div
                    key={step.title}
                    className="sonic-card p-6 group hover:border-primary/30 transition-all duration-300"
                  >
                    <div className="flex items-start gap-4">
                      <div className={`p-3 rounded-xl bg-gradient-to-br ${step.color} border border-primary/10 group-hover:scale-105 transition-transform duration-300`}>
                        <Icon className="w-6 h-6 text-primary" />
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center gap-3 mb-2">
                          <span className="text-xs font-mono text-muted-foreground/60">
                            {String(index + 1).padStart(2, '0')}
                          </span>
                          <h3 className="text-lg font-semibold" style={{ fontFamily: 'var(--font-clash)' }}>
                            {step.title}
                          </h3>
                        </div>
                        <p className="text-body-sm text-muted-foreground">
                          {step.description}
                        </p>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Pipeline connector visualization */}
            <div className="hidden md:flex justify-center mt-8">
              <div className="flex items-center gap-2 px-6 py-3 rounded-full bg-secondary/50 border border-border">
                <Rss className="w-4 h-4 text-muted-foreground" />
                <ArrowRight className="w-4 h-4 text-primary/50" />
                <Brain className="w-4 h-4 text-muted-foreground" />
                <ArrowRight className="w-4 h-4 text-primary/50" />
                <FileAudio className="w-4 h-4 text-muted-foreground" />
                <ArrowRight className="w-4 h-4 text-primary/50" />
                <Volume2 className="w-4 h-4 text-primary" />
              </div>
            </div>
          </section>

          {/* Technology Section - REDESIGNED */}
          <section className="sonic-card p-8 md:p-10 animate-fade-in-up delay-300" data-testid="tech-section-v2">
            {/* Header */}
            <div className="flex items-center gap-3 mb-4">
              <div className="p-3 rounded-xl bg-gradient-to-br from-primary/20 to-primary/5 border border-primary/20">
                <Code2 className="w-6 h-6 text-primary" />
              </div>
              <h2 className="text-display-sm" style={{ fontFamily: 'var(--font-clash)' }}>
                Built with Modern Tech
              </h2>
            </div>
            <p className="text-body-md text-muted-foreground mb-8">
              PodForger is built on a robust, scalable architecture designed for reliability
              and performance. Our hybrid cloud approach combines the best of both worlds—powerful
              GPU infrastructure for voice synthesis with reliable cloud services for everything else.
            </p>

            {/* 3-Column Layout: Tech Cards | AI Visualization | Tech Cards */}
            <div className="grid grid-cols-2 lg:grid-cols-[1fr_auto_1fr] gap-4 lg:gap-6 items-center">
              {/* Left Column - First 2 Tech Cards */}
              <div className="flex flex-col gap-4">
                {TECH_STACK.slice(0, 2).map((tech) => (
                  <div
                    key={tech.name}
                    className="p-4 rounded-xl bg-secondary/50 border border-border hover:border-primary/30 transition-colors"
                  >
                    <p className="font-semibold text-foreground mb-1">{tech.name}</p>
                    <p className="text-sm text-muted-foreground">{tech.description}</p>
                  </div>
                ))}
              </div>

              {/* Center - AI Visualization (hidden on mobile, spans both columns) */}
              <div className="hidden lg:flex items-center justify-center">
                <div className="relative w-40 h-40">
                  {/* Outer glow ring */}
                  <div className="absolute inset-0 rounded-2xl bg-gradient-to-br from-primary/15 to-lime-500/10 border border-primary/20 animate-pulse" style={{ animationDuration: '3s' }} />
                  {/* Inner card */}
                  <div className="absolute inset-3 rounded-xl bg-gradient-to-br from-secondary to-secondary/70 border border-border/80 flex items-center justify-center backdrop-blur-sm">
                    <div className="text-center px-2">
                      <div className="relative">
                        <Brain className="w-9 h-9 text-primary mx-auto mb-2" />
                        <Sparkles className="absolute -top-1 -right-1 w-4 h-4 text-lime-400 animate-pulse" />
                      </div>
                      <p className="text-xs font-medium text-foreground">Self-Hosted AI</p>
                      <p className="text-[10px] text-primary/80">Your Data, Your Control</p>
                    </div>
                  </div>
                </div>
              </div>

              {/* Right Column - Last 2 Tech Cards */}
              <div className="flex flex-col gap-4">
                {TECH_STACK.slice(2, 4).map((tech) => (
                  <div
                    key={tech.name}
                    className="p-4 rounded-xl bg-secondary/50 border border-border hover:border-primary/30 transition-colors"
                  >
                    <p className="font-semibold text-foreground mb-1">{tech.name}</p>
                    <p className="text-sm text-muted-foreground">{tech.description}</p>
                  </div>
                ))}
              </div>
            </div>
          </section>

          {/* Team Section */}
          <section className="sonic-card p-8 md:p-10 animate-fade-in-up delay-400">
            <div className="flex flex-col md:flex-row gap-8 items-center">
              <div className="flex-shrink-0">
                <div className="relative">
                  <div className="w-32 h-32 rounded-2xl bg-gradient-to-br from-primary/20 to-primary/5 border border-primary/20 flex items-center justify-center overflow-hidden">
                    <Image
                      src="/assets/default_podcast_logo.png"
                      alt="Innovation Ways"
                      width={80}
                      height={80}
                      className="opacity-80"
                    />
                  </div>
                  <div className="absolute -bottom-2 -right-2 p-2 rounded-lg bg-gradient-to-br from-lime-500/30 to-lime-500/10 border border-lime-500/20">
                    <Globe className="w-4 h-4 text-lime-400" />
                  </div>
                </div>
              </div>
              <div className="flex-1 text-center md:text-left">
                <div className="flex items-center gap-3 mb-4 justify-center md:justify-start">
                  <div className="p-2 rounded-lg bg-primary/10">
                    <Users className="w-5 h-5 text-primary" />
                  </div>
                  <h2 className="text-display-sm" style={{ fontFamily: 'var(--font-clash)' }}>
                    Our Team
                  </h2>
                </div>
                <p className="text-body-lg text-muted-foreground mb-4">
                  PodForger is developed by <strong className="text-foreground">Innovation-Ways</strong>,
                  a technology company focused on creating innovative AI-powered solutions that make
                  everyday tasks easier and more efficient.
                </p>
                <p className="text-body-md text-muted-foreground">
                  We&apos;re passionate about leveraging cutting-edge AI technology to solve real-world
                  problems and deliver exceptional user experiences.
                </p>
              </div>
            </div>
          </section>

          {/* CTA Section */}
          <section className="text-center py-12 animate-fade-in-up delay-500">
            <div className="sonic-card p-10 bg-gradient-to-br from-primary/10 via-transparent to-lime-500/5 border-primary/20">
              <h2 className="text-display-sm mb-4" style={{ fontFamily: 'var(--font-clash)' }}>
                Ready to Get Started?
              </h2>
              <p className="text-body-lg text-muted-foreground mb-8 max-w-xl mx-auto">
                Join thousands of users who have transformed their news consumption with PodForger.
              </p>
              <div className="flex flex-col sm:flex-row gap-4 justify-center">
                <Link
                  href="/register"
                  className="inline-flex items-center justify-center gap-2 px-8 py-4 rounded-xl bg-primary text-primary-foreground font-semibold hover:bg-primary/90 transition-all hover:scale-105"
                >
                  Start Creating Free
                  <ArrowRight className="w-4 h-4" />
                </Link>
                <Link
                  href="/contact"
                  className="inline-flex items-center justify-center gap-2 px-8 py-4 rounded-xl bg-secondary border border-border text-foreground font-semibold hover:bg-secondary/80 hover:border-primary/30 transition-all"
                >
                  Contact Us
                </Link>
              </div>
            </div>
          </section>
        </div>

        {/* Footer Navigation */}
        <div className="mt-16 pt-8 border-t border-border/50 flex flex-wrap gap-6 justify-center text-sm">
          <Link href="/" className="text-muted-foreground hover:text-primary transition-colors">
            Home
          </Link>
          <span className="text-border">|</span>
          <Link href="/contact" className="text-muted-foreground hover:text-primary transition-colors">
            Contact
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
