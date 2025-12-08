/**
 * Public Podcasts API Client
 * F083: Public Library Subscriptions
 *
 * API functions for fetching public podcasts (no auth required)
 */

import type {
  PublicPodcastListResponse,
  PublicPodcastListParams,
  PublicPodcastForDiscover,
} from '@/src/types/api/public-podcasts.generated';

// Call backend directly for public endpoints (no auth required)
// Hardcoded URL since env vars are inlined at build time and may be stale
const API_BASE = 'http://localhost:8000/api/v1';

/**
 * List public podcasts with optional filtering
 *
 * @param params - Query parameters for filtering and pagination
 * @returns List of public podcasts
 */
export async function listPublicPodcasts(
  params: PublicPodcastListParams = {}
): Promise<PublicPodcastListResponse> {
  const searchParams = new URLSearchParams();

  if (params.search) searchParams.set('search', params.search);
  if (params.language) searchParams.set('language', params.language);
  if (params.topic) searchParams.set('topic', params.topic);
  if (params.orderBy) searchParams.set('orderBy', params.orderBy);
  if (params.orderDirection) searchParams.set('orderDirection', params.orderDirection);
  if (params.limit !== undefined) searchParams.set('limit', String(params.limit));
  if (params.offset !== undefined) searchParams.set('offset', String(params.offset));

  const queryString = searchParams.toString();
  const url = `${API_BASE}/public/podcasts${queryString ? `?${queryString}` : ''}`;

  const response = await fetch(url);

  if (!response.ok) {
    throw new Error(`Failed to fetch public podcasts: ${response.statusText}`);
  }

  const data = await response.json();

  // Transform the response to match our interface
  // The backend returns items, we transform to podcasts
  return {
    podcasts: (data.items || data.podcasts || []).map(
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      (item: any): PublicPodcastForDiscover => ({
        id: item.podcastId || item.id,
        title: item.title,
        description: item.description,
        coverImageUrl: item.coverImageUrl || null,
        subscriberCount: item.subscriberCount || 0,
        episodeCount: item.episodeCount || 0,
        latestEpisodeAt: item.lastEpisodeDate || item.latestEpisodeAt || null,
        ownerUsername: item.ownerUsername,
        languageCode: item.languageCode,
        topicKeywords: item.topicKeywords,
      })
    ),
    total: data.total,
    limit: data.limit,
    offset: data.offset,
  };
}

/**
 * Get a single public podcast by ID
 *
 * @param podcastId - The podcast ID
 * @returns Public podcast details
 */
export async function getPublicPodcast(
  podcastId: number
): Promise<PublicPodcastForDiscover> {
  const response = await fetch(`${API_BASE}/public/podcasts/${podcastId}`);

  if (!response.ok) {
    throw new Error(`Failed to fetch public podcast: ${response.statusText}`);
  }

  const item = await response.json();

  return {
    id: item.podcastId || item.id,
    title: item.title,
    description: item.description,
    coverImageUrl: item.coverImageUrl || null,
    subscriberCount: item.subscriberCount || 0,
    episodeCount: item.episodeCount || 0,
    latestEpisodeAt: item.lastEpisodeDate || item.latestEpisodeAt || null,
    ownerUsername: item.ownerUsername,
    languageCode: item.languageCode,
    topicKeywords: item.topicKeywords,
  };
}
