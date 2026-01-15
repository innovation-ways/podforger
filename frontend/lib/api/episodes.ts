/**
 * Episodes API Client
 * Provides functions for interacting with episode endpoints
 */

import { apiClient, API_BASE_URL } from './client';
import type {
  EpisodeDetailResponse,
  EpisodeListResponse,
  EpisodeGenerationRequest,
  EpisodeGenerationResponse,
  EpisodeStatusResponse,
  EpisodeRetryResponse,
  EpisodeStatisticsResponse,
  RecentEpisodesResponse,
  EpisodeFilteredListResponse,
  EpisodePublishResponse,
  PublishEpisodeOptions,
  AdjacentEpisodesResponse,
  EpisodeCastersResponse,
} from '@/lib/types/episode';

/**
 * Get episode detail with all relationships (segments, topics, articles)
 */
export async function getEpisodeDetail(episodeId: number): Promise<EpisodeDetailResponse> {
  return apiClient<EpisodeDetailResponse>(`/episodes/${episodeId}`);
}

/**
 * List episodes for a specific podcast
 */
export async function listEpisodesByPodcast(
  podcastId: number,
  params?: {
    page?: number;
    perPage?: number;
    status?: string;
  }
): Promise<EpisodeListResponse> {
  const queryParams = new URLSearchParams();
  if (params?.page) queryParams.append('page', params.page.toString());
  if (params?.perPage) queryParams.append('perPage', params.perPage.toString());
  if (params?.status) queryParams.append('status', params.status);

  const queryString = queryParams.toString();
  const endpoint = `/episodes/podcasts/${podcastId}/episodes${queryString ? `?${queryString}` : ''}`;

  return apiClient<EpisodeListResponse>(endpoint);
}

/**
 * Trigger episode generation for a podcast
 */
export async function triggerEpisodeGeneration(
  request: EpisodeGenerationRequest
): Promise<EpisodeGenerationResponse> {
  return apiClient<EpisodeGenerationResponse>('/episodes/generate', {
    method: 'POST',
    body: JSON.stringify(request),
  });
}

/**
 * Get episode generation status with progress tracking
 */
export async function getEpisodeStatus(episodeId: number): Promise<EpisodeStatusResponse> {
  return apiClient<EpisodeStatusResponse>(`/episodes/${episodeId}/status`);
}

/**
 * Retry failed episode generation
 */
export async function retryEpisode(episodeId: number): Promise<EpisodeRetryResponse> {
  return apiClient<EpisodeRetryResponse>(`/episodes/${episodeId}/retry`, {
    method: 'POST',
  });
}

/**
 * Get episode statistics (segments, duration, costs)
 */
export async function getEpisodeStatistics(episodeId: number): Promise<EpisodeStatisticsResponse> {
  return apiClient<EpisodeStatisticsResponse>(`/episodes/${episodeId}/statistics`);
}

/**
 * Get recent episodes for authenticated user
 */
export async function getRecentEpisodes(limit?: number): Promise<RecentEpisodesResponse> {
  const queryParams = new URLSearchParams();
  if (limit) queryParams.append('limit', limit.toString());

  const queryString = queryParams.toString();
  const endpoint = `/episodes/recent${queryString ? `?${queryString}` : ''}`;

  return apiClient<RecentEpisodesResponse>(endpoint);
}

/**
 * Get all episodes with filtering
 */
export async function getAllEpisodes(params?: {
  page?: number;
  perPage?: number;
  podcastId?: number;
  status?: string;
  dateFrom?: string;
  dateTo?: string;
}): Promise<EpisodeFilteredListResponse> {
  const queryParams = new URLSearchParams();
  if (params?.page) queryParams.append('page', params.page.toString());
  if (params?.perPage) queryParams.append('perPage', params.perPage.toString());
  if (params?.podcastId) queryParams.append('podcastId', params.podcastId.toString());
  if (params?.status) queryParams.append('status', params.status);
  if (params?.dateFrom) queryParams.append('dateFrom', params.dateFrom);
  if (params?.dateTo) queryParams.append('dateTo', params.dateTo);

  const queryString = queryParams.toString();
  const endpoint = `/episodes${queryString ? `?${queryString}` : ''}`;

  return apiClient<EpisodeFilteredListResponse>(endpoint);
}

/**
 * Delete an episode
 */
export async function deleteEpisode(episodeId: number): Promise<void> {
  return apiClient<void>(`/episodes/${episodeId}`, {
    method: 'DELETE',
  });
}

/**
 * Get episode audio stream URL
 * Returns the frontend proxy URL for use in <audio> elements.
 * The proxy handles authentication by forwarding the Bearer token to the backend.
 */
export function getEpisodeAudioUrl(episodeId: number): string {
  // Use frontend proxy to handle authentication for <audio> elements
  // The proxy at /api/episodes/[id]/audio forwards to backend with Bearer token
  return `/api/episodes/${episodeId}/audio`;
}

/**
 * Get segment audio stream URL
 * Returns the frontend proxy URL for use in <audio> elements.
 * The proxy handles authentication by forwarding the Bearer token to the backend.
 */
export function getSegmentAudioUrl(episodeId: number, segmentId: number): string {
  // Use frontend proxy to handle authentication for <audio> elements
  return `/api/episodes/${episodeId}/segments/${segmentId}/audio`;
}

/**
 * Get episode audio download URL
 * Returns a presigned URL that expires after 24 hours
 */
export async function getEpisodeAudioDownloadUrl(episodeId: number): Promise<{
  episodeId: number;
  downloadUrl: string;
  expiresInHours: number;
}> {
  return apiClient<{
    episodeId: number;
    downloadUrl: string;
    expiresInHours: number;
  }>(`/episodes/${episodeId}/download`);
}

/**
 * F025: Publish an episode publicly
 * Requires Pro tier subscription
 * F101: Optionally make podcast public when publishing
 */
export async function publishEpisode(
  episodeId: number,
  options?: PublishEpisodeOptions
): Promise<EpisodePublishResponse> {
  const requestOptions: RequestInit = {
    method: 'POST',
  };

  // Only send body if makePodcastPublic is true
  if (options?.makePodcastPublic) {
    requestOptions.body = JSON.stringify({ makePodcastPublic: true });
  }

  return apiClient<EpisodePublishResponse>(`/episodes/${episodeId}/publish`, requestOptions);
}

/**
 * F025: Unpublish a public episode
 * Makes episode private again
 */
export async function unpublishEpisode(episodeId: number): Promise<EpisodePublishResponse> {
  return apiClient<EpisodePublishResponse>(`/episodes/${episodeId}/unpublish`, {
    method: 'POST',
  });
}

/**
 * F026: Fetch public episodes for library browsing
 * Returns paginated list of public episodes with filtering
 */
export async function fetchPublicEpisodes(params?: {
  content_area?: string;
  page?: number;
  per_page?: number;
}): Promise<import('@/lib/types/episode').PublicEpisodeListResponse> {
  const queryParams = new URLSearchParams();
  if (params?.content_area) queryParams.append('content_area', params.content_area);
  if (params?.page) queryParams.append('page', params.page.toString());
  if (params?.per_page) queryParams.append('per_page', params.per_page.toString());

  const queryString = queryParams.toString();
  const endpoint = `/episodes/public${queryString ? `?${queryString}` : ''}`;

  return apiClient<import('@/lib/types/episode').PublicEpisodeListResponse>(endpoint);
}

// ========================================
// Episode Detail Redesign API Functions
// ========================================

/**
 * Get adjacent episodes (prev/next) for navigation
 * Returns previous and next completed episodes within the same podcast
 */
export async function getAdjacentEpisodes(episodeId: number): Promise<AdjacentEpisodesResponse> {
  return apiClient<AdjacentEpisodesResponse>(`/episodes/${episodeId}/adjacent`);
}

/**
 * Get all casters participating in an episode's segments
 * Returns caster details keyed by caster ID for efficient lookup
 */
export async function getEpisodeCasters(episodeId: number): Promise<EpisodeCastersResponse> {
  return apiClient<EpisodeCastersResponse>(`/episodes/${episodeId}/casters`);
}

/**
 * Get caster avatar URL
 * Uses frontend proxy to handle authentication for <img> elements.
 * The proxy forwards requests to the backend with Bearer token.
 * Uses fallback chain: caster avatar → caster_ref avatar → default
 */
export function getCasterAvatarUrl(casterId: number): string {
  // Use relative URL so it goes through the frontend proxy at /api/v1/[...path]
  // The proxy adds authentication headers that browser image requests can't include
  return `/api/v1/casters/${casterId}/avatar`;
}
