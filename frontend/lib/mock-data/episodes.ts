/**
 * Mock Data for Episode Management Module
 * Used for development and testing before API integration
 */

import type {
  EpisodeListItem,
  EpisodeDetail,
  EpisodeSegment,
  EpisodeTopic,
  SourceArticle,
  ResearchSource,
} from '@/lib/types/episode';

/**
 * Mock episodes list data
 */
export const MOCK_EPISODES: EpisodeListItem[] = [
  {
    episode_id: 1,
    episode_number: 5,
    title: 'AI Breakthroughs and Climate Tech',
    status: 'completed',
    publish_date: '2025-10-28T09:00:00Z',
    duration_seconds: 1245, // 20:45
    audio_url: '/audio/episode-5.mp3',
    thumbnail_url: '/images/episode-5-thumb.jpg',
    created_at: '2025-10-27T12:00:00Z',
    updated_at: '2025-10-27T14:30:00Z',
  },
  {
    episode_id: 2,
    episode_number: 4,
    title: 'Software Development Trends 2025',
    status: 'generating_audio',
    publish_date: null,
    duration_seconds: null,
    audio_url: null,
    thumbnail_url: null,
    created_at: '2025-10-27T08:00:00Z',
    updated_at: '2025-10-27T10:15:00Z',
  },
  {
    episode_id: 3,
    episode_number: 3,
    title: 'Quantum Computing Advances',
    status: 'failed',
    publish_date: null,
    duration_seconds: null,
    audio_url: null,
    thumbnail_url: null,
    created_at: '2025-10-26T14:00:00Z',
    updated_at: '2025-10-26T15:45:00Z',
  },
  {
    episode_id: 4,
    episode_number: 2,
    title: 'Renewable Energy Innovations',
    status: 'completed',
    publish_date: '2025-10-26T09:00:00Z',
    duration_seconds: 1180, // 19:40
    audio_url: '/audio/episode-2.mp3',
    thumbnail_url: '/images/episode-2-thumb.jpg',
    created_at: '2025-10-25T10:00:00Z',
    updated_at: '2025-10-25T12:20:00Z',
  },
  {
    episode_id: 5,
    episode_number: 1,
    title: 'Space Exploration Update',
    status: 'completed',
    publish_date: '2025-10-25T09:00:00Z',
    duration_seconds: 1320, // 22:00
    audio_url: '/audio/episode-1.mp3',
    thumbnail_url: '/images/episode-1-thumb.jpg',
    created_at: '2025-10-24T11:00:00Z',
    updated_at: '2025-10-24T13:30:00Z',
  },
  {
    episode_id: 6,
    episode_number: 6,
    title: 'Cybersecurity Trends 2025',
    status: 'writing_script',
    publish_date: null,
    duration_seconds: null,
    audio_url: null,
    thumbnail_url: null,
    created_at: '2025-10-28T15:00:00Z',
    updated_at: '2025-10-28T15:30:00Z',
  },
];

/**
 * Mock segments for episode detail
 */
const MOCK_SEGMENTS: EpisodeSegment[] = [
  {
    episode_segment_id: 1,
    segment_type: 'intro',
    segment_order: 1,
    duration_seconds: 30,
    audio_url: '/audio/episode-1-intro.mp3',
    script: 'Welcome to Tech News Daily, your source for the latest in technology and innovation. I\'m Alex, and today we\'re diving into some exciting developments in AI and climate technology.',
    casters: [
      {
        caster_id: 1,
        name: 'Alex',
        voice_description: 'Professional, warm, enthusiastic',
      },
    ],
  },
  {
    episode_segment_id: 2,
    segment_type: 'news',
    segment_order: 2,
    duration_seconds: 120,
    audio_url: '/audio/episode-1-news.mp3',
    script: 'Let\'s start with the headlines. OpenAI has announced GPT-5, promising breakthrough capabilities in reasoning and multimodal understanding. Meanwhile, Tesla has unveiled their latest solar roof technology that\'s 30% more efficient than previous models.',
    casters: [
      {
        caster_id: 1,
        name: 'Alex',
        voice_description: 'Professional, warm, enthusiastic',
      },
    ],
  },
  {
    episode_segment_id: 3,
    segment_type: 'main_transition',
    segment_order: 3,
    duration_seconds: 10,
    audio_url: '/audio/episode-1-transition-1.mp3',
    script: 'Now, let\'s dive deeper into our main topics for today.',
    casters: [
      {
        caster_id: 1,
        name: 'Alex',
        voice_description: 'Professional, warm, enthusiastic',
      },
    ],
  },
  {
    episode_segment_id: 4,
    segment_type: 'topic',
    segment_order: 4,
    duration_seconds: 300,
    audio_url: '/audio/episode-1-topic-1.mp3',
    script: 'Our first topic is about the latest breakthrough in AI language models. Researchers at Stanford have developed a new architecture that reduces training costs by 50% while improving performance.',
    casters: [
      {
        caster_id: 1,
        name: 'Alex',
        voice_description: 'Professional, warm, enthusiastic',
      },
      {
        caster_id: 2,
        name: 'Maya',
        voice_description: 'Technical, precise, analytical',
      },
    ],
  },
  {
    episode_segment_id: 5,
    segment_type: 'quick_transition',
    segment_order: 5,
    duration_seconds: 5,
    audio_url: '/audio/episode-1-transition-2.mp3',
    script: 'Moving on to our next topic...',
    casters: [
      {
        caster_id: 1,
        name: 'Alex',
        voice_description: 'Professional, warm, enthusiastic',
      },
    ],
  },
  {
    episode_segment_id: 6,
    segment_type: 'topic',
    segment_order: 6,
    duration_seconds: 280,
    audio_url: '/audio/episode-1-topic-2.mp3',
    script: 'Climate technology is seeing massive investments this quarter. Breakthrough Energy Ventures has committed $1 billion to carbon capture startups.',
    casters: [
      {
        caster_id: 2,
        name: 'Maya',
        voice_description: 'Technical, precise, analytical',
      },
      {
        caster_id: 1,
        name: 'Alex',
        voice_description: 'Professional, warm, enthusiastic',
      },
    ],
  },
  {
    episode_segment_id: 7,
    segment_type: 'outro',
    segment_order: 7,
    duration_seconds: 45,
    audio_url: '/audio/episode-1-outro.mp3',
    script: 'That\'s all for today\'s episode of Tech News Daily. Thanks for listening! Don\'t forget to subscribe for daily updates on technology and innovation. I\'m Alex, and we\'ll see you tomorrow!',
    casters: [
      {
        caster_id: 1,
        name: 'Alex',
        voice_description: 'Professional, warm, enthusiastic',
      },
    ],
  },
];

/**
 * Mock research sources
 */
const MOCK_RESEARCH_SOURCES: ResearchSource[] = [
  {
    sourceId: 1,
    url: 'https://arxiv.org/abs/2024/ai-efficiency',
    title: 'Efficient Training of Large Language Models',
    description: 'Research paper on reducing training costs for LLMs',
    retrievedAt: '2025-10-27T10:00:00Z',
  },
  {
    sourceId: 2,
    url: 'https://techcrunch.com/2025/10/ai-breakthrough',
    title: 'Stanford Announces AI Breakthrough',
    description: 'Coverage of Stanford\'s new AI architecture',
    retrievedAt: '2025-10-27T10:15:00Z',
  },
  {
    sourceId: 3,
    url: 'https://nature.com/carbon-capture',
    title: 'Carbon Capture Technology Advances',
    description: 'Scientific analysis of carbon capture methods',
    retrievedAt: '2025-10-27T11:00:00Z',
  },
];

/**
 * Mock topics for episode detail
 */
const MOCK_TOPICS: EpisodeTopic[] = [
  {
    topicId: 1,
    podcastId: 1,
    title: 'AI Language Model Efficiency',
    description: 'New architectures and techniques for reducing AI training costs while improving performance',
    topicSource: 'llm',
    isUsed: false,
    usedInEpisodeId: null,
    status: 'active',
    relevanceScore: 95,
    sourceArticleCount: 2,
    createdDate: '2025-10-27T09:00:00Z',
    researchSources: [MOCK_RESEARCH_SOURCES[0], MOCK_RESEARCH_SOURCES[1]],
  },
  {
    topicId: 2,
    podcastId: 1,
    title: 'Climate Technology Investments',
    description: 'Recent funding and developments in carbon capture and renewable energy technologies',
    topicSource: 'llm',
    isUsed: false,
    usedInEpisodeId: null,
    status: 'active',
    relevanceScore: 88,
    sourceArticleCount: 1,
    createdDate: '2025-10-27T09:30:00Z',
    researchSources: [MOCK_RESEARCH_SOURCES[2]],
  },
];

/**
 * Mock source articles
 */
const MOCK_SOURCE_ARTICLES: SourceArticle[] = [
  {
    article_id: 1,
    title: 'OpenAI Announces GPT-5 with Enhanced Reasoning',
    url: 'https://techcrunch.com/2025/10/openai-gpt5',
    summary: 'OpenAI has unveiled GPT-5, featuring breakthrough capabilities in logical reasoning, multimodal understanding, and reduced hallucinations. The model shows significant improvements in mathematical problem-solving and code generation.',
    published_at: '2025-10-27T08:00:00Z',
    rss_source: {
      source_id: 101,
      name: 'TechCrunch',
    },
  },
  {
    article_id: 2,
    title: 'Tesla Unveils Next-Generation Solar Roof',
    url: 'https://electrek.co/2025/10/tesla-solar',
    summary: 'Tesla has introduced its latest solar roof technology, boasting 30% improved efficiency and 40% lower installation costs. The new design integrates seamlessly with Powerwall 3 for complete energy independence.',
    published_at: '2025-10-27T09:30:00Z',
    rss_source: {
      source_id: 102,
      name: 'Electrek',
    },
  },
  {
    article_id: 3,
    title: 'Breakthrough Energy Commits $1B to Carbon Capture',
    url: 'https://bloomberg.com/2025/10/breakthrough-energy',
    summary: 'Bill Gates\' Breakthrough Energy Ventures has announced a $1 billion commitment to carbon capture startups, marking the largest single investment in climate tech this year.',
    published_at: '2025-10-27T11:00:00Z',
    rss_source: {
      source_id: 103,
      name: 'Bloomberg',
    },
  },
  {
    article_id: 4,
    title: 'Stanford Develops Cost-Efficient AI Training Method',
    url: 'https://news.stanford.edu/2025/10/ai-training',
    summary: 'Stanford researchers have developed a novel architecture that reduces large language model training costs by 50% while improving benchmark performance by 12%.',
    published_at: '2025-10-27T07:00:00Z',
    rss_source: {
      source_id: 104,
      name: 'Stanford News',
    },
  },
];

/**
 * Complete mock episode detail
 */
export const MOCK_EPISODE_DETAIL: EpisodeDetail = {
  episode_id: 1,
  episode_number: 5,
  title: 'AI Breakthroughs and Climate Tech',
  status: 'completed',
  publish_date: '2025-10-28T09:00:00Z',
  duration_seconds: 1245,
  audio_url: '/audio/episode-5.mp3',
  thumbnail_url: '/images/episode-5-thumb.jpg',
  created_at: '2025-10-27T12:00:00Z',
  updated_at: '2025-10-27T14:30:00Z',
  error_message: null,
  segments: MOCK_SEGMENTS,
  topics: MOCK_TOPICS,
  source_articles: MOCK_SOURCE_ARTICLES,
  podcast: {
    podcast_id: 1,
    title: 'Tech News Daily',
    cover_image_url: '/images/tech-news-daily-cover.jpg',
  },
};

/**
 * Mock episode detail for in-progress episode
 */
export const MOCK_EPISODE_IN_PROGRESS: EpisodeDetail = {
  episode_id: 2,
  episode_number: 4,
  title: 'Software Development Trends 2025',
  status: 'generating_audio',
  publish_date: null,
  duration_seconds: null,
  audio_url: null,
  thumbnail_url: null,
  created_at: '2025-10-27T08:00:00Z',
  updated_at: '2025-10-27T10:15:00Z',
  error_message: null,
  segments: [],
  topics: [
    {
      topicId: 3,
      podcastId: 1,
      title: 'Rust in Production',
      description: 'Adoption trends of Rust in enterprise environments',
      topicSource: 'llm',
      isUsed: false,
      usedInEpisodeId: null,
      status: 'active',
      relevanceScore: 82,
      sourceArticleCount: 0,
      createdDate: '2025-10-27T08:30:00Z',
      researchSources: [],
    },
    {
      topicId: 4,
      podcastId: 1,
      title: 'AI-Assisted Development',
      description: 'Impact of AI coding assistants on developer productivity',
      topicSource: 'llm',
      isUsed: false,
      usedInEpisodeId: null,
      status: 'active',
      relevanceScore: 90,
      sourceArticleCount: 0,
      createdDate: '2025-10-27T08:45:00Z',
      researchSources: [],
    },
  ],
  source_articles: [],
  podcast: {
    podcast_id: 1,
    title: 'Tech News Daily',
    cover_image_url: '/images/tech-news-daily-cover.jpg',
  },
};

/**
 * Mock episode detail for failed episode
 */
export const MOCK_EPISODE_FAILED: EpisodeDetail = {
  episode_id: 3,
  episode_number: 3,
  title: 'Quantum Computing Advances',
  status: 'failed',
  publish_date: null,
  duration_seconds: null,
  audio_url: null,
  thumbnail_url: null,
  created_at: '2025-10-26T14:00:00Z',
  updated_at: '2025-10-26T15:45:00Z',
  error_message: 'Failed to generate audio: TTS service timeout after 3 retry attempts',
  segments: [],
  topics: [],
  source_articles: [],
  podcast: {
    podcast_id: 1,
    title: 'Tech News Daily',
    cover_image_url: '/images/tech-news-daily-cover.jpg',
  },
};

/**
 * Mock hook for fetching episodes list
 * Returns mock data immediately for development
 */
export function useMockEpisodes(podcastId: number, filters?: { status?: string; sortBy?: string }) {
  let episodes = [...MOCK_EPISODES];

  // Apply status filter
  if (filters?.status && filters.status !== 'all') {
    episodes = episodes.filter((ep) => ep.status === filters.status);
  }

  // Apply sorting
  if (filters?.sortBy === 'date_asc') {
    episodes.sort((a, b) => new Date(a.created_at).getTime() - new Date(b.created_at).getTime());
  } else {
    // Default: date_desc
    episodes.sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime());
  }

  return {
    data: episodes,
    isLoading: false,
    error: null as Error | null,
    refetch: () => Promise.resolve({ data: episodes }),
  };
}

/**
 * Mock hook for fetching single episode detail
 * Returns appropriate mock data based on episode ID
 */
export function useMockEpisode(episodeId: number) {
  let episode: EpisodeDetail;

  if (episodeId === 2) {
    episode = MOCK_EPISODE_IN_PROGRESS;
  } else if (episodeId === 3) {
    episode = MOCK_EPISODE_FAILED;
  } else {
    episode = MOCK_EPISODE_DETAIL;
  }

  return {
    data: episode,
    isLoading: false,
    error: null as Error | null,
    refetch: () => Promise.resolve({ data: episode }),
  };
}

/**
 * Mock hook for generating new episode
 */
export function useMockGenerateEpisode() {
  return {
    mutate: (data: { podcast_id: number }) => {
      console.log('Mock: Generating episode for podcast', data.podcast_id);
      // Simulate async operation
      return Promise.resolve({
        episode_id: Math.floor(Math.random() * 1000),
        message: 'Episode generation started',
      });
    },
    isLoading: false,
    error: null as Error | null,
  };
}

/**
 * Mock hook for retrying failed episode
 */
export function useMockRetryEpisode() {
  return {
    mutate: (episodeId: number) => {
      console.log('Mock: Retrying episode', episodeId);
      return Promise.resolve({
        message: 'Episode generation restarted',
      });
    },
    isLoading: false,
    error: null as Error | null,
  };
}
