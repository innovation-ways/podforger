/**
 * Audio Service
 *
 * F070: NextAuth.js Migration
 * Authentication is handled via httpOnly session cookies.
 */

import type { components } from '@/src/types/api/audio.generated';

type GenerateSegmentAudioResponse = components['schemas']['GenerateSegmentAudioResponse'];
type GenerateEpisodeAudioResponse = components['schemas']['GenerateEpisodeAudioResponse'];
type ConcatenateEpisodeRequest = components['schemas']['ConcatenateEpisodeRequest'];
type ConcatenateEpisodeResponse = components['schemas']['ConcatenateEpisodeResponse'];
type EpisodeAudioStatusResponse = components['schemas']['EpisodeAudioStatusResponse'];
type ErrorResponse = components['schemas']['ErrorResponse'];

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

class AudioService {
  /**
   * Get request options with credentials
   * Authentication is handled via httpOnly session cookie (F070)
   */
  private getRequestOptions(method: string, body?: string): RequestInit {
    return {
      method,
      headers: {
        'Content-Type': 'application/json',
      },
      credentials: 'include', // Send httpOnly session cookie
      ...(body && { body }),
    };
  }

  /**
   * Handle API errors
   */
  private async handleError(response: Response): Promise<never> {
    const error: ErrorResponse = await response.json();
    throw new Error(error.detail);
  }

  /**
   * Generate audio for a single segment
   * POST /api/v1/audio/segments/{segmentId}/generate
   */
  async generateSegmentAudio(segmentId: number): Promise<GenerateSegmentAudioResponse> {
    const response = await fetch(
      `${API_BASE}/audio/segments/${segmentId}/generate`,
      this.getRequestOptions('POST')
    );

    if (!response.ok) {
      return this.handleError(response);
    }

    return response.json();
  }

  /**
   * Generate audio for all episode segments
   * POST /api/v1/audio/episodes/{episodeId}/generate
   */
  async generateEpisodeAudio(episodeId: number): Promise<GenerateEpisodeAudioResponse> {
    const response = await fetch(
      `${API_BASE}/audio/episodes/${episodeId}/generate`,
      this.getRequestOptions('POST')
    );

    if (!response.ok) {
      return this.handleError(response);
    }

    return response.json();
  }

  /**
   * Concatenate episode segments into final audio
   * POST /api/v1/audio/episodes/{episodeId}/concatenate
   */
  async concatenateEpisode(
    episodeId: number,
    request: Partial<ConcatenateEpisodeRequest> = {}
  ): Promise<ConcatenateEpisodeResponse> {
    const response = await fetch(
      `${API_BASE}/audio/episodes/${episodeId}/concatenate`,
      this.getRequestOptions('POST', JSON.stringify(request))
    );

    if (!response.ok) {
      return this.handleError(response);
    }

    return response.json();
  }

  /**
   * Get episode audio generation status
   * GET /api/v1/audio/episodes/{episodeId}/status
   */
  async getEpisodeAudioStatus(episodeId: number): Promise<EpisodeAudioStatusResponse> {
    const response = await fetch(
      `${API_BASE}/audio/episodes/${episodeId}/status`,
      this.getRequestOptions('GET')
    );

    if (!response.ok) {
      return this.handleError(response);
    }

    return response.json();
  }

  /**
   * Poll episode audio status until completion or failure
   * @param episodeId Episode ID
   * @param interval Polling interval in ms (default 5000)
   * @param timeout Max polling time in ms (default 30 minutes)
   * @param onProgress Optional callback for progress updates
   * @returns Promise that resolves when episode audio is complete
   */
  async pollUntilComplete(
    episodeId: number,
    interval: number = 5000,
    timeout: number = 30 * 60 * 1000,
    onProgress?: (status: EpisodeAudioStatusResponse) => void
  ): Promise<EpisodeAudioStatusResponse> {
    const startTime = Date.now();

    while (Date.now() - startTime < timeout) {
      const status = await this.getEpisodeAudioStatus(episodeId);

      // Call progress callback if provided
      if (onProgress) {
        onProgress(status);
      }

      // Check terminal states
      if (status.status === 'completed') {
        return status;
      }

      if (status.status === 'failed') {
        throw new Error('Episode audio generation failed');
      }

      // Wait before next poll
      await new Promise(resolve => setTimeout(resolve, interval));
    }

    throw new Error('Episode audio generation timeout');
  }

  /**
   * Get estimated completion percentage based on segment status
   */
  getCompletionPercentage(status: EpisodeAudioStatusResponse): number {
    if (status.segments.length === 0) return 0;

    const completedSegments = status.segments.filter(
      seg => seg.status === 'completed'
    ).length;

    return Math.round((completedSegments / status.segments.length) * 100);
  }
}

export const audioService = new AudioService();
