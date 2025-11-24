import { HeroSection } from "@/components/landing/HeroSection";
import { FeaturedPodcastCard } from "@/components/landing/FeaturedPodcastCard";
import { FeatureCardsSection } from "@/components/landing/FeatureCardsSection";
import { SamplePodcastsSection } from "@/components/landing/SamplePodcastsSection";
import { PricingSection } from "@/components/landing/PricingSection";
import { Footer } from "@/components/layout/Footer";
import { FEATURED_PODCAST } from "@/lib/mock-data/podcasts";
import { Headphones, Play } from "lucide-react";

export default function LandingPage() {
  return (
    <main id="main-content" role="main" tabIndex={-1} className="relative overflow-hidden">
      {/* Hero Section */}
      <HeroSection />

      {/* Featured Podcast Section */}
      <section className="section-padding relative" id="explore">
        {/* Background decoration */}
        <div className="absolute inset-0 bg-mesh-gradient opacity-30" />

        <div className="container-sonic relative">
          <div className="text-center mb-12">
            <span className="text-label text-primary mb-4 block">Featured</span>
            <h2 className="text-display-sm mb-4" style={{ fontFamily: 'var(--font-clash)' }}>
              Podcast of the Day
            </h2>
            <p className="text-body-lg text-muted-foreground">
              Discover what creators are building with PodForger
            </p>
          </div>

          {/* Featured Card with enhanced styling */}
          <div className="max-w-3xl mx-auto">
            <div className="sonic-card p-6 md:p-8">
              <div className="flex flex-col md:flex-row gap-6 items-center">
                {/* Cover Image Placeholder */}
                <div className="relative w-48 h-48 rounded-2xl overflow-hidden flex-shrink-0 group">
                  <div className="absolute inset-0 bg-gradient-to-br from-primary/20 to-primary/5 flex items-center justify-center">
                    <Headphones className="w-16 h-16 text-primary/50" />
                  </div>
                  {/* Play overlay */}
                  <div className="absolute inset-0 bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center cursor-pointer">
                    <div className="w-14 h-14 rounded-full bg-primary flex items-center justify-center">
                      <Play className="w-6 h-6 text-primary-foreground ml-1" />
                    </div>
                  </div>
                </div>

                {/* Content */}
                <div className="flex-1 text-center md:text-left">
                  <span className="text-label text-primary mb-2 block">AI Generated</span>
                  <h3 className="text-display-sm mb-3" style={{ fontFamily: 'var(--font-clash)' }}>
                    Tech Today Daily
                  </h3>
                  <p className="text-muted-foreground mb-4">
                    Your daily dose of technology news, AI breakthroughs, and startup stories - all generated automatically from curated RSS feeds.
                  </p>
                  <div className="flex flex-wrap gap-2 justify-center md:justify-start">
                    <span className="px-3 py-1 rounded-full glass text-xs">Technology</span>
                    <span className="px-3 py-1 rounded-full glass text-xs">AI</span>
                    <span className="px-3 py-1 rounded-full glass text-xs">Startups</span>
                  </div>
                </div>
              </div>

              {/* Audio Waveform Preview */}
              <div className="mt-6 pt-6 border-t border-border/50">
                <div className="flex items-center gap-4">
                  <button className="w-10 h-10 rounded-full bg-primary text-primary-foreground flex items-center justify-center hover:scale-105 transition-transform">
                    <Play className="w-4 h-4 ml-0.5" />
                  </button>
                  <div className="flex-1 h-12 flex items-center gap-0.5">
                    {Array.from({ length: 60 }).map((_, i) => (
                      <div
                        key={i}
                        className="flex-1 bg-primary/30 rounded-full transition-all hover:bg-primary/60"
                        style={{
                          height: `${20 + Math.sin(i * 0.3) * 40 + Math.random() * 20}%`,
                        }}
                      />
                    ))}
                  </div>
                  <span className="text-sm text-muted-foreground">12:34</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <FeatureCardsSection />

      {/* Sample Podcasts */}
      <SamplePodcastsSection />

      {/* CTA Section */}
      <section className="section-padding relative overflow-hidden">
        <div className="absolute inset-0 bg-hero-gradient" />

        <div className="container-sonic relative text-center">
          <h2 className="text-display-md mb-6" style={{ fontFamily: 'var(--font-clash)' }}>
            Ready to Create Your <span className="text-gradient">Podcast</span>?
          </h2>
          <p className="text-body-xl text-muted-foreground mb-10 max-w-2xl mx-auto">
            Join thousands of creators who are transforming their content with AI-powered podcast generation.
          </p>
          <a
            href="/register"
            className="btn-primary inline-flex items-center gap-2 text-lg px-10 py-5"
          >
            Get Started Free
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 8l4 4m0 0l-4 4m4-4H3" />
            </svg>
          </a>
        </div>
      </section>

      {/* Pricing Section */}
      <PricingSection />

      {/* Footer */}
      <Footer />
    </main>
  );
}
