import { HeroSection } from "@/components/landing/HeroSection";
import { FeaturedPodcastCard } from "@/components/landing/FeaturedPodcastCard";
import { FeatureCardsSection } from "@/components/landing/FeatureCardsSection";
import { SamplePodcastsSection } from "@/components/landing/SamplePodcastsSection";
import { PricingSection } from "@/components/landing/PricingSection";
import { Footer } from "@/components/layout/Footer";
import { FEATURED_PODCAST } from "@/lib/mock-data/podcasts";

export default function LandingPage() {
  return (
    <main id="main-content" role="main" tabIndex={-1}>
      <HeroSection />

      {/* Featured Podcast Section */}
      <section className="py-16 px-4 max-w-7xl mx-auto">
        <h2 className="text-2xl md:text-3xl font-bold text-center mb-8">
          🎙️ Podcast of the Day
        </h2>
        <div className="max-w-2xl mx-auto">
          <FeaturedPodcastCard podcast={FEATURED_PODCAST} />
        </div>
      </section>

      <FeatureCardsSection />

      <SamplePodcastsSection />

      <PricingSection />

      <Footer />
    </main>
  );
}
