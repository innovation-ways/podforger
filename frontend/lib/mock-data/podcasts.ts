/**
 * Mock data for podcast listings and featured podcasts
 * Used in landing page and podcast discovery features
 */

/**
 * Featured podcast displayed prominently on landing page
 */
export interface FeaturedPodcast {
  id: string;
  title: string;
  description: string;
  imageUrl: string;
  episodeCount: number;
  updateFrequency: string;
  category: string;
  latestEpisode: {
    title: string;
    date: string;
    duration: string;
  };
}

/**
 * Sample podcast for discovery and browsing
 */
export interface SamplePodcast {
  id: string;
  title: string;
  description: string;
  imageUrl: string;
  episodeCount: number;
  category: string;
  updateFrequency: string;
}

/**
 * Featured podcast - Tech News Daily
 */
export const FEATURED_PODCAST: FeaturedPodcast = {
  id: 'tech-news-daily',
  title: 'Tech News Daily',
  description: 'Your daily dose of technology news, AI breakthroughs, and software innovation. Stay informed with our AI-powered news curation and multi-host discussions.',
  imageUrl: 'https://placehold.co/600x400/8B5CF6/FFFFFF?text=Tech+News+Daily',
  episodeCount: 247,
  updateFrequency: 'Daily',
  category: 'Technology',
  latestEpisode: {
    title: 'AI Regulation Updates and Quantum Computing Breakthroughs',
    date: '2025-11-01',
    duration: '24:35',
  },
};

/**
 * Sample podcasts for discovery section
 */
export const SAMPLE_PODCASTS: SamplePodcast[] = [
  {
    id: 'ai-weekly',
    title: 'AI Weekly',
    description: 'Deep dive into artificial intelligence, machine learning, and the future of automation. Expert analysis of the latest AI research and industry applications.',
    imageUrl: 'https://placehold.co/600x400/06B6D4/FFFFFF?text=AI+Weekly',
    episodeCount: 156,
    category: 'AI & Machine Learning',
    updateFrequency: 'Weekly',
  },
  {
    id: 'climate-chronicles',
    title: 'Climate Chronicles',
    description: 'Environmental news and climate science updates. Track the latest developments in sustainability, renewable energy, and climate policy worldwide.',
    imageUrl: 'https://placehold.co/600x400/10B981/FFFFFF?text=Climate+Chronicles',
    episodeCount: 203,
    category: 'Environment',
    updateFrequency: 'Twice Weekly',
  },
  {
    id: 'space-exploration',
    title: 'Space Exploration',
    description: 'Journey through the cosmos with updates on space missions, astronomical discoveries, and the latest from NASA, SpaceX, and beyond.',
    imageUrl: 'https://placehold.co/600x400/3B82F6/FFFFFF?text=Space+Exploration',
    episodeCount: 189,
    category: 'Science',
    updateFrequency: 'Weekly',
  },
  {
    id: 'health-wellness',
    title: 'Health & Wellness',
    description: 'Evidence-based health news covering medical breakthroughs, nutrition science, mental health, and wellness trends backed by research.',
    imageUrl: 'https://placehold.co/600x400/EC4899/FFFFFF?text=Health+%26+Wellness',
    episodeCount: 312,
    category: 'Health',
    updateFrequency: 'Daily',
  },
];

/**
 * Get sample podcasts data (synchronous for client components)
 */
export function getSamplePodcasts() {
  return {
    featured: FEATURED_PODCAST,
    samples: SAMPLE_PODCASTS,
  };
}
