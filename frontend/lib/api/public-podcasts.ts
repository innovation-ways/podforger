/**
 * Public Podcasts API Client
 * F083: Public Library Subscriptions
 *
 * API functions for fetching public podcasts
 * - Podcast list: Uses authenticated API to exclude user's own podcasts
 * - Episode endpoints: Auth required
 */

import { apiClient } from './client';
import type {
  PublicPodcastListResponse,
  PublicPodcastListParams,
  PublicPodcastForDiscover,
  PublicEpisodeListItem,
  PublicEpisodeListResponse,
  PublicEpisodeDetailResponse,
  LandingPageResponse,
} from '@/src/types/api/public-podcasts.generated';

// Call backend directly for public endpoints (no auth required)
// Use NEXT_PUBLIC_API_URL (inlined at build time) with fallback to dev URL
const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

/**
 * List public podcasts with optional filtering
 *
 * Uses authenticated API call to automatically exclude user's own podcasts
 * from the Discover tab (backend filters based on current user).
 *
 * @param params - Query parameters for filtering and pagination
 * @returns List of public podcasts (excluding user's own when authenticated)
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
  // Always exclude own podcasts when authenticated
  searchParams.set('excludeOwn', 'true');

  const queryString = searchParams.toString();
  const endpoint = `/podcasts/public${queryString ? `?${queryString}` : ''}`;

  // Use apiClient for authenticated requests - this passes the JWT token
  // which allows backend to identify user and exclude their own podcasts
  const data = await apiClient<{
    items: Array<{
      podcastId: number;
      title: string;
      description: string | null;
      coverImageUrl?: string | null;
      subscriberCount?: number;
      episodeCount: number;
      targetDurationMinutes?: number | null;
      lastEpisodeDate?: string | null;
      ownerUsername?: string;
      ownerDisplayName?: string;
      languageCode?: string;
      topicKeywords?: string[];
    }>;
    total: number;
    limit: number;
    offset: number;
  }>(endpoint);

  // Transform the response to match our interface
  return {
    podcasts: (data.items || []).map(
      (item): PublicPodcastForDiscover => ({
        id: item.podcastId,
        title: item.title,
        description: item.description,
        coverImageUrl: item.coverImageUrl || null,
        subscriberCount: item.subscriberCount || 0,
        episodeCount: item.episodeCount || 0,
        targetDurationMinutes: item.targetDurationMinutes ?? null,
        latestEpisodeAt: item.lastEpisodeDate || null,
        ownerUsername: item.ownerUsername,
        ownerDisplayName: item.ownerDisplayName,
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
  const response = await fetch(`${API_BASE}/podcasts/public/${podcastId}`);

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
    targetDurationMinutes: item.targetDurationMinutes ?? null,
    latestEpisodeAt: item.lastEpisodeDate || item.latestEpisodeAt || null,
    ownerUsername: item.ownerUsername,
    ownerDisplayName: item.ownerDisplayName,
    languageCode: item.languageCode,
    topicKeywords: item.topicKeywords,
  };
}


// =============================================================================
// F083: Public Podcast Episodes (Auth Required)
// =============================================================================

/**
 * List published episodes for a public podcast
 *
 * @param podcastId - The public podcast ID
 * @param params - Pagination parameters
 * @returns List of published episodes
 */
export async function listPublicPodcastEpisodes(
  podcastId: number,
  params: { limit?: number; offset?: number } = {}
): Promise<PublicEpisodeListResponse> {
  const searchParams = new URLSearchParams();
  if (params.limit !== undefined) searchParams.set('limit', String(params.limit));
  if (params.offset !== undefined) searchParams.set('offset', String(params.offset));

  const queryString = searchParams.toString();
  const endpoint = `/podcasts/public/${podcastId}/episodes${queryString ? `?${queryString}` : ''}`;

  // Use apiClient for authentication
  const data = await apiClient<{
    items: Array<{
      episodeId: number;
      episodeNumber: number;
      title: string | null;
      description: string | null;
      audioDurationSeconds: number | null;
      publishedDate: string | null;
      publicPublishedDate: string | null;
      createdAt: string;
    }>;
    total: number;
    limit: number;
    offset: number;
  }>(endpoint);

  return {
    episodes: data.items.map((item): PublicEpisodeListItem => ({
      episodeId: item.episodeId,
      episodeNumber: item.episodeNumber,
      title: item.title,
      description: item.description,
      audioDurationSeconds: item.audioDurationSeconds,
      publishedDate: item.publishedDate,
      publicPublishedDate: item.publicPublishedDate,
      createdAt: item.createdAt,
    })),
    total: data.total,
    limit: data.limit,
    offset: data.offset,
  };
}

/**
 * Get published episode detail with segments and topics
 *
 * @param podcastId - The public podcast ID
 * @param episodeId - The episode ID
 * @returns Episode details with segments and topics
 */
export async function getPublicEpisodeDetail(
  podcastId: number,
  episodeId: number
): Promise<PublicEpisodeDetailResponse> {
  const endpoint = `/podcasts/public/${podcastId}/episodes/${episodeId}`;

  // Use apiClient for authentication
  const data = await apiClient<{
    episodeId: number;
    podcastId: number;
    podcastTitle: string;
    episodeNumber: number;
    title: string | null;
    description: string | null;
    status: string;
    audioDurationSeconds: number | null;
    publishedDate: string | null;
    publicPublishedDate: string | null;
    createdAt: string;
    segments: Array<{
      segmentId: number;
      segmentType: string;
      segmentOrder: number;
      scriptText: string | null;
      participatingCasters: number[];
      audioDurationSeconds: number | null;
      topicId: number | null;
    }>;
    topics: Array<{
      topicId: number;
      title: string;
      description: string | null;
      researchSources: Array<{
        sourceId: number;
        url: string;
        title: string;
        description: string | null;
      }>;
    }>;
  }>(endpoint);

  return {
    episodeId: data.episodeId,
    podcastId: data.podcastId,
    podcastTitle: data.podcastTitle,
    episodeNumber: data.episodeNumber,
    title: data.title,
    description: data.description,
    status: data.status,
    audioDurationSeconds: data.audioDurationSeconds,
    publishedDate: data.publishedDate,
    publicPublishedDate: data.publicPublishedDate,
    createdAt: data.createdAt,
    segments: data.segments,
    topics: data.topics,
  };
}


// =============================================================================
// F091: Landing Page Podcasts
// =============================================================================

/**
 * Get podcasts featured on the landing page with their latest episodes
 *
 * This is a public endpoint that doesn't require authentication.
 *
 * @returns List of landing page podcasts with latest episode info
 */
export async function getLandingPagePodcasts(): Promise<LandingPageResponse> {
  // F091: Fixed URL path - was /public/podcasts, should be /podcasts/public
  const response = await fetch(`${API_BASE}/podcasts/public/landing-page`);

  if (!response.ok) {
    throw new Error(`Failed to fetch landing page podcasts: ${response.statusText}`);
  }

  return response.json();
}
