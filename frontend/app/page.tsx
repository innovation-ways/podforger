import { HeroSection } from "@/components/landing/HeroSection";
import { HowItWorksSection } from "@/components/landing/HowItWorksSection";
import { FeatureCardsSection } from "@/components/landing/FeatureCardsSection";
import { PersonasSection } from "@/components/landing/PersonasSection";
import { SamplePodcastsSection } from "@/components/landing/SamplePodcastsSection";
import { PricingSection } from "@/components/landing/PricingSection";
import { CreatorModeBanner } from "@/components/landing/CreatorModeBanner";
import { Footer } from "@/components/layout/Footer";

export default function LandingPage() {
  return (
    <main id="main-content" role="main" tabIndex={-1} className="relative overflow-x-hidden">
      {/* 1. Hero Section */}
      <HeroSection />

      {/* 2. How It Works */}
      <HowItWorksSection />

      {/* 3. Features */}
      <FeatureCardsSection />

      {/* 4. Use Case Personas */}
      <PersonasSection />

      {/* 5. Sample Podcasts */}
      <SamplePodcastsSection />

      {/* 6. CTA Section */}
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

      {/* 7. Pricing */}
      <PricingSection />

      {/* 8. Creator Mode Banner */}
      <CreatorModeBanner />

      {/* 9. Footer */}
      <Footer />
    </main>
  );
}
