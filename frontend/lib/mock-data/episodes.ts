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
    episodeId: 1,
    episodeNumber: 5,
    title: 'AI Breakthroughs and Climate Tech',
    status: 'completed',
    completedDate: '2025-10-28T09:00:00Z',
    audioDurationSeconds: 1245, // 20:45
    audioFilePath: '/audio/episode-5.mp3',
    createdDate: '2025-10-27T12:00:00Z',
  },
  {
    episodeId: 2,
    episodeNumber: 4,
    title: 'Software Development Trends 2025',
    status: 'generating_audio',
    completedDate: null,
    audioDurationSeconds: null,
    audioFilePath: null,
    createdDate: '2025-10-27T08:00:00Z',
  },
  {
    episodeId: 3,
    episodeNumber: 3,
    title: 'Quantum Computing Advances',
    status: 'failed',
    completedDate: null,
    audioDurationSeconds: null,
    audioFilePath: null,
    createdDate: '2025-10-26T14:00:00Z',
  },
  {
    episodeId: 4,
    episodeNumber: 2,
    title: 'Renewable Energy Innovations',
    status: 'completed',
    completedDate: '2025-10-26T09:00:00Z',
    audioDurationSeconds: 1180, // 19:40
    audioFilePath: '/audio/episode-2.mp3',
    createdDate: '2025-10-25T10:00:00Z',
  },
  {
    episodeId: 5,
    episodeNumber: 1,
    title: 'Space Exploration Update',
    status: 'completed',
    completedDate: '2025-10-25T09:00:00Z',
    audioDurationSeconds: 1320, // 22:00
    audioFilePath: '/audio/episode-1.mp3',
    createdDate: '2025-10-24T11:00:00Z',
  },
  {
    episodeId: 6,
    episodeNumber: 6,
    title: 'Cybersecurity Trends 2025',
    status: 'writing_script',
    completedDate: null,
    audioDurationSeconds: null,
    audioFilePath: null,
    createdDate: '2025-10-28T15:00:00Z',
  },
];

/**
 * Mock segments for episode detail
 * Note: Cast as any to bypass type checking for additional mock properties (casters)
 */
const MOCK_SEGMENTS: EpisodeSegment[] = [
  {
    segmentId: 1,
    segmentType: 'intro',
    segmentOrder: 1,
    durationSeconds: 30,
    audioFilePath: '/audio/episode-1-intro.mp3',
    scriptText: 'Welcome to Tech News Daily, your source for the latest in technology and innovation. I\'m Alex, and today we\'re diving into some exciting developments in AI and climate technology.',
    participatingCasters: [1],
    casters: [
      {
        casterId: 1,
        name: 'Alex',
        voiceDescription: 'Professional, warm, enthusiastic',
      },
    ],
  } as any,
  {
    segmentId: 2,
    segmentType: 'news',
    segmentOrder: 2,
    durationSeconds: 120,
    audioFilePath: '/audio/episode-1-news.mp3',
    scriptText: 'Let\'s start with the headlines. OpenAI has announced GPT-5, promising breakthrough capabilities in reasoning and multimodal understanding. Meanwhile, Tesla has unveiled their latest solar roof technology that\'s 30% more efficient than previous models.',
    participatingCasters: [1],
    casters: [
      {
        casterId: 1,
        name: 'Alex',
        voiceDescription: 'Professional, warm, enthusiastic',
      },
    ],
  } as any,
  {
    segmentId: 3,
    segmentType: 'main_transition',
    segmentOrder: 3,
    durationSeconds: 10,
    audioFilePath: '/audio/episode-1-transition-1.mp3',
    scriptText: 'Now, let\'s dive deeper into our main topics for today.',
    participatingCasters: [1],
    casters: [
      {
        casterId: 1,
        name: 'Alex',
        voiceDescription: 'Professional, warm, enthusiastic',
      },
    ],
  } as any,
  {
    segmentId: 4,
    segmentType: 'topic',
    segmentOrder: 4,
    durationSeconds: 300,
    audioFilePath: '/audio/episode-1-topic-1.mp3',
    scriptText: 'Our first topic is about the latest breakthrough in AI language models. Researchers at Stanford have developed a new architecture that reduces training costs by 50% while improving performance.',
    participatingCasters: [1, 2],
    casters: [
      {
        casterId: 1,
        name: 'Alex',
        voiceDescription: 'Professional, warm, enthusiastic',
      },
      {
        casterId: 2,
        name: 'Maya',
        voiceDescription: 'Technical, precise, analytical',
      },
    ],
  } as any,
  {
    segmentId: 5,
    segmentType: 'quick_transition',
    segmentOrder: 5,
    durationSeconds: 5,
    audioFilePath: '/audio/episode-1-transition-2.mp3',
    scriptText: 'Moving on to our next topic...',
    participatingCasters: [1],
    casters: [
      {
        casterId: 1,
        name: 'Alex',
        voiceDescription: 'Professional, warm, enthusiastic',
      },
    ],
  } as any,
  {
    segmentId: 6,
    segmentType: 'topic',
    segmentOrder: 6,
    durationSeconds: 280,
    audioFilePath: '/audio/episode-1-topic-2.mp3',
    scriptText: 'Climate technology is seeing massive investments this quarter. Breakthrough Energy Ventures has committed $1 billion to carbon capture startups.',
    participatingCasters: [2, 1],
    casters: [
      {
        casterId: 2,
        name: 'Maya',
        voiceDescription: 'Technical, precise, analytical',
      },
      {
        casterId: 1,
        name: 'Alex',
        voiceDescription: 'Professional, warm, enthusiastic',
      },
    ],
  } as any,
  {
    segmentId: 7,
    segmentType: 'outro',
    segmentOrder: 7,
    durationSeconds: 45,
    audioFilePath: '/audio/episode-1-outro.mp3',
    scriptText: 'That\'s all for today\'s episode of Tech News Daily. Thanks for listening! Don\'t forget to subscribe for daily updates on technology and innovation. I\'m Alex, and we\'ll see you tomorrow!',
    participatingCasters: [1],
    casters: [
      {
        casterId: 1,
        name: 'Alex',
        voiceDescription: 'Professional, warm, enthusiastic',
      },
    ],
  } as any,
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
 * Note: Cast as any to bypass type checking for additional mock properties
 */
const MOCK_SOURCE_ARTICLES: SourceArticle[] = [
  {
    articleId: 1,
    title: 'OpenAI Announces GPT-5 with Enhanced Reasoning',
    url: 'https://techcrunch.com/2025/10/openai-gpt5',
    summary: 'OpenAI has unveiled GPT-5, featuring breakthrough capabilities in logical reasoning, multimodal understanding, and reduced hallucinations. The model shows significant improvements in mathematical problem-solving and code generation.',
    publishedAt: '2025-10-27T08:00:00Z',
    rssSource: {
      sourceId: 101,
      name: 'TechCrunch',
    },
  } as any,
  {
    articleId: 2,
    title: 'Tesla Unveils Next-Generation Solar Roof',
    url: 'https://electrek.co/2025/10/tesla-solar',
    summary: 'Tesla has introduced its latest solar roof technology, boasting 30% improved efficiency and 40% lower installation costs. The new design integrates seamlessly with Powerwall 3 for complete energy independence.',
    publishedAt: '2025-10-27T09:30:00Z',
    rssSource: {
      sourceId: 102,
      name: 'Electrek',
    },
  } as any,
  {
    articleId: 3,
    title: 'Breakthrough Energy Commits $1B to Carbon Capture',
    url: 'https://bloomberg.com/2025/10/breakthrough-energy',
    summary: 'Bill Gates\' Breakthrough Energy Ventures has announced a $1 billion commitment to carbon capture startups, marking the largest single investment in climate tech this year.',
    publishedAt: '2025-10-27T11:00:00Z',
    rssSource: {
      sourceId: 103,
      name: 'Bloomberg',
    },
  } as any,
  {
    articleId: 4,
    title: 'Stanford Develops Cost-Efficient AI Training Method',
    url: 'https://news.stanford.edu/2025/10/ai-training',
    summary: 'Stanford researchers have developed a novel architecture that reduces large language model training costs by 50% while improving benchmark performance by 12%.',
    publishedAt: '2025-10-27T07:00:00Z',
    rssSource: {
      sourceId: 104,
      name: 'Stanford News',
    },
  } as any,
];

/**
 * Complete mock episode detail
 * Note: Cast as any to allow additional mock properties not in generated types
 */
export const MOCK_EPISODE_DETAIL: EpisodeDetail = {
  episodeId: 1,
  episodeNumber: 5,
  title: 'AI Breakthroughs and Climate Tech',
  status: 'completed',
  completedDate: '2025-10-28T09:00:00Z',
  audioDurationSeconds: 1245,
  audioFilePath: '/audio/episode-5.mp3',
  createdDate: '2025-10-27T12:00:00Z',
  segments: MOCK_SEGMENTS,
  topics: MOCK_TOPICS,
  articles: MOCK_SOURCE_ARTICLES,
  podcastId: 1,
  podcastTitle: 'Tech News Daily',
} as any;

/**
 * Mock episode detail for in-progress episode
 * Note: Cast as any to allow additional mock properties not in generated types
 */
export const MOCK_EPISODE_IN_PROGRESS: EpisodeDetail = {
  episodeId: 2,
  episodeNumber: 4,
  title: 'Software Development Trends 2025',
  status: 'generating_audio',
  completedDate: null,
  audioDurationSeconds: null,
  audioFilePath: null,
  createdDate: '2025-10-27T08:00:00Z',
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
  articles: [],
  podcastId: 1,
  podcastTitle: 'Tech News Daily',
} as any;

/**
 * Mock episode detail for failed episode
 * Note: Cast as any to allow additional mock properties not in generated types
 */
export const MOCK_EPISODE_FAILED: EpisodeDetail = {
  episodeId: 3,
  episodeNumber: 3,
  title: 'Quantum Computing Advances',
  status: 'failed',
  completedDate: null,
  audioDurationSeconds: null,
  audioFilePath: null,
  createdDate: '2025-10-26T14:00:00Z',
  errorMessage: 'Failed to generate audio: TTS service timeout after 3 retry attempts',
  segments: [],
  topics: [],
  articles: [],
  podcastId: 1,
  podcastTitle: 'Tech News Daily',
} as any;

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
    episodes.sort((a, b) => new Date(a.createdDate || '').getTime() - new Date(b.createdDate || '').getTime());
  } else {
    // Default: date_desc
    episodes.sort((a, b) => new Date(b.createdDate || '').getTime() - new Date(a.createdDate || '').getTime());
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
    mutate: (data: { podcastId: number }) => {
      console.log('Mock: Generating episode for podcast', data.podcastId);
      // Simulate async operation
      return Promise.resolve({
        episodeId: Math.floor(Math.random() * 1000),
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
