/**
 * Mock data for Podcast Management Module (DD-F004)
 * Includes podcasts, content areas, and casters
 */

import { Podcast, ContentArea, Caster } from '@/lib/types/wizard';

/**
 * Mock podcasts for development and testing
 */
export const MOCK_PODCASTS: Podcast[] = [
  {
    podcastId: 1,
    userId: 1,
    title: "Tech News Daily",
    description: "Your daily dose of technology news and AI updates",
    language: "en",
    category: "Technology",
    topicKeywords: ["AI", "tech", "news", "innovation"],
    coverImageUrl: "https://placehold.co/400x400/8B5CF6/FFFFFF?text=Tech+News",
    status: "active",
    targetDurationMinutes: 20,
    segmentMix: {
      includeIntro: true,
      includeNews: true,
      includeTopics: true,
      includeOutro: true,
    },
    episodeFrequency: "daily",
    publicationSchedule: {
      timeOfDay: "09:00",
    },
    hostCasterId: 1,
    guestCasterIds: [2, 3],
    contentAreaIds: [1, 2], // Tech & AI, Finance
    isPublic: true,
    isActive: true,
    episodeStats: {
      total: 45,
      published: 42,
      draft: 2,
      generating: 1,
    },
    createdDate: "2025-09-15T10:00:00Z",
  },
  {
    podcastId: 2,
    userId: 1,
    title: "Garden Guru Weekly",
    description: "Weekly gardening tips, plant care, and landscaping ideas",
    language: "en",
    category: "Leisure",
    topicKeywords: ["gardening", "plants", "landscaping"],
    coverImageUrl: "https://placehold.co/400x400/10B981/FFFFFF?text=Garden+Guru",
    status: "active",
    targetDurationMinutes: 30,
    segmentMix: {
      includeIntro: true,
      includeNews: false,
      includeTopics: true,
      includeOutro: true,
    },
    episodeFrequency: "weekly",
    publicationSchedule: {
      dayOfWeek: 6, // Saturday
      timeOfDay: "08:00",
    },
    hostCasterId: 2,
    guestCasterIds: [],
    contentAreaIds: [3], // Gardening
    isPublic: true,
    isActive: true,
    episodeStats: {
      total: 12,
      published: 10,
      draft: 1,
      generating: 1,
    },
    createdDate: "2025-08-01T14:00:00Z",
  },
  {
    podcastId: 3,
    userId: 1,
    title: "Home Improvement Hub",
    description: "DIY projects, renovation tips, and interior design inspiration",
    language: "en",
    category: "Leisure",
    topicKeywords: ["DIY", "renovation", "design"],
    status: "archived",
    targetDurationMinutes: 45,
    segmentMix: {
      includeIntro: true,
      includeNews: true,
      includeTopics: true,
      includeOutro: false,
    },
    episodeFrequency: "manual",
    hostCasterId: 1,
    guestCasterIds: [3],
    contentAreaIds: [4, 5], // Home Renovations, Health
    isPublic: false,
    isActive: true,
    episodeStats: {
      total: 8,
      published: 8,
      draft: 0,
      generating: 0,
    },
    createdDate: "2025-07-10T11:00:00Z",
    archivedAt: "2025-09-20T15:00:00Z",
  },
  {
    podcastId: 4,
    userId: 1,
    title: "Finance & Investing Weekly",
    description: "Stock market analysis, investment strategies, and personal finance tips",
    language: "en",
    category: "Business",
    topicKeywords: ["stocks", "investing", "personal finance"],
    coverImageUrl: "https://placehold.co/400x400/3B82F6/FFFFFF?text=Finance+Weekly",
    status: "active",
    targetDurationMinutes: 25,
    segmentMix: {
      includeIntro: true,
      includeNews: true,
      includeTopics: true,
      includeOutro: true,
    },
    episodeFrequency: "weekly",
    publicationSchedule: {
      dayOfWeek: 1, // Monday
      timeOfDay: "07:00",
    },
    hostCasterId: 3,
    guestCasterIds: [1],
    contentAreaIds: [2], // Finance & Investing
    isPublic: true,
    isActive: true,
    episodeStats: {
      total: 24,
      published: 22,
      draft: 1,
      generating: 1,
    },
    createdDate: "2025-06-01T09:00:00Z",
  },
];

/**
 * Mock content areas for development and testing
 */
export const MOCK_CONTENT_AREAS: ContentArea[] = [
  {
    contentAreaId: 1,
    name: "Tech & AI",
    slug: "tech-ai",
    description: "Technology news, artificial intelligence, and software development",
    iconName: "cpu",
    displayOrder: 1,
    isActive: true,
    createdAt: "2025-06-01T00:00:00Z",
    updatedAt: "2025-10-01T00:00:00Z",
  },
  {
    contentAreaId: 2,
    name: "Finance & Investing",
    slug: "finance-investing",
    description: "Personal finance, stock market, and investment strategies",
    iconName: "trending-up",
    displayOrder: 2,
    isActive: true,
    createdAt: "2025-06-01T00:00:00Z",
    updatedAt: "2025-10-01T00:00:00Z",
  },
  {
    contentAreaId: 3,
    name: "Gardening",
    slug: "gardening",
    description: "Gardening tips, plant care, and landscaping",
    iconName: "flower",
    displayOrder: 3,
    isActive: true,
    createdAt: "2025-06-01T00:00:00Z",
    updatedAt: "2025-10-01T00:00:00Z",
  },
  {
    contentAreaId: 4,
    name: "Home Renovations",
    slug: "home-renovations",
    description: "DIY home improvement, renovation projects, and interior design",
    iconName: "home",
    displayOrder: 4,
    isActive: true,
    createdAt: "2025-06-01T00:00:00Z",
    updatedAt: "2025-10-01T00:00:00Z",
  },
  {
    contentAreaId: 5,
    name: "Health & Fitness",
    slug: "health-fitness",
    description: "Wellness, exercise, nutrition, and mental health",
    iconName: "heart-pulse",
    displayOrder: 5,
    isActive: true,
    createdAt: "2025-06-01T00:00:00Z",
    updatedAt: "2025-10-01T00:00:00Z",
  },
  {
    contentAreaId: 6,
    name: "Business & Entrepreneurship",
    slug: "business-entrepreneurship",
    description: "Startups, business strategies, and entrepreneurial insights",
    iconName: "briefcase",
    displayOrder: 6,
    isActive: true,
    createdAt: "2025-06-01T00:00:00Z",
    updatedAt: "2025-10-01T00:00:00Z",
  },
];

/**
 * Mock casters for development and testing
 */
export const MOCK_CASTERS: Caster[] = [
  {
    casterId: 1,
    name: "Alex Thompson",
    casterName: "Alex Thompson",
    voiceId: "alloy",
    voiceProvider: "openai",
    voiceFilename: "alloy",
    languageCode: "en",
    isActive: true,
    personalityPrompt: "Professional, enthusiastic tech journalist with a passion for AI",
    sampleAudioUrl: "/samples/alex-sample.mp3",
  },
  {
    casterId: 2,
    name: "Sarah Martinez",
    casterName: "Sarah Martinez",
    voiceId: "nova",
    voiceProvider: "openai",
    voiceFilename: "nova",
    languageCode: "en",
    isActive: true,
    personalityPrompt: "Warm, knowledgeable gardening expert with a calming presence",
    sampleAudioUrl: "/samples/sarah-sample.mp3",
  },
  {
    casterId: 3,
    name: "David Chen",
    casterName: "David Chen",
    voiceId: "onyx",
    voiceProvider: "openai",
    voiceFilename: "onyx",
    languageCode: "en",
    isActive: true,
    personalityPrompt: "Analytical finance expert with clear explanations",
    sampleAudioUrl: "/samples/david-sample.mp3",
  },
];

/**
 * Helper to get active podcasts
 */
export function getActivePodcasts(): Podcast[] {
  return MOCK_PODCASTS.filter(p => p.status === 'active');
}

/**
 * Helper to get archived podcasts
 */
export function getArchivedPodcasts(): Podcast[] {
  return MOCK_PODCASTS.filter(p => p.status === 'archived');
}

/**
 * Helper to get podcast by ID
 */
export function getPodcastById(id: number): Podcast | undefined {
  return MOCK_PODCASTS.find(p => p.podcastId === id);
}

/**
 * Helper to get content area by ID
 */
export function getContentAreaById(id: number): ContentArea | undefined {
  return MOCK_CONTENT_AREAS.find(ca => ca.contentAreaId === id);
}

/**
 * Helper to get caster by ID
 */
export function getCasterById(id: number): Caster | undefined {
  return MOCK_CASTERS.find(c => c.casterId === id);
}
