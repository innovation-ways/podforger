/**
 * useAudioPlayer Hook
 * Shared audio player logic for episode playback
 * Extracted from InlineAudioPlayer and EpisodeAudioPlayer to eliminate code duplication
 */

import { useRef, useState, useEffect } from 'react';

export interface UseAudioPlayerOptions {
  audioUrl: string;
  initialVolume?: number;
  onEnded?: () => void;
}

export interface UseAudioPlayerReturn {
  audioRef: React.RefObject<HTMLAudioElement | null>;
  isPlaying: boolean;
  currentTime: number;
  duration: number;
  volume: number;
  isMuted: boolean;
  togglePlayPause: () => void;
  handleSeek: (value: number[]) => void;
  handleVolumeChange: (value: number[]) => void;
  toggleMute: () => void;
}

/**
 * Custom hook for audio player functionality
 *
 * Provides complete audio control including:
 * - Play/pause toggle
 * - Seek (scrubbing)
 * - Volume control
 * - Mute/unmute
 * - Time and duration tracking
 *
 * @param options - Configuration options
 * @returns Audio player state and control functions
 *
 * @example
 * ```tsx
 * const audioPlayer = useAudioPlayer({
 *   audioUrl: '/audio/episode.mp3',
 *   initialVolume: 0.8,
 *   onEnded: () => console.log('Playback ended'),
 * });
 *
 * return (
 *   <div>
 *     <audio ref={audioPlayer.audioRef} src={audioUrl} />
 *     <button onClick={audioPlayer.togglePlayPause}>
 *       {audioPlayer.isPlaying ? 'Pause' : 'Play'}
 *     </button>
 *   </div>
 * );
 * ```
 */
export function useAudioPlayer({
  audioUrl,
  initialVolume = 1,
  onEnded,
}: UseAudioPlayerOptions): UseAudioPlayerReturn {
  const audioRef = useRef<HTMLAudioElement>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [volume, setVolume] = useState(initialVolume);
  const [isMuted, setIsMuted] = useState(false);
  const [previousVolume, setPreviousVolume] = useState(initialVolume);

  // Set up audio event listeners
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    const updateTime = () => setCurrentTime(audio.currentTime);
    const updateDuration = () => setDuration(audio.duration);
    const handleEnded = () => {
      setIsPlaying(false);
      if (onEnded) {
        onEnded();
      }
    };

    audio.addEventListener('timeupdate', updateTime);
    audio.addEventListener('loadedmetadata', updateDuration);
    audio.addEventListener('ended', handleEnded);

    return () => {
      audio.removeEventListener('timeupdate', updateTime);
      audio.removeEventListener('loadedmetadata', updateDuration);
      audio.removeEventListener('ended', handleEnded);
    };
  }, [onEnded]);

  // Sync volume with audio element
  useEffect(() => {
    const audio = audioRef.current;
    if (audio) {
      audio.volume = isMuted ? 0 : volume;
    }
  }, [volume, isMuted]);

  /**
   * Toggle between play and pause states
   */
  const togglePlayPause = () => {
    const audio = audioRef.current;
    if (!audio) return;

    if (isPlaying) {
      audio.pause();
    } else {
      audio.play().catch((error) => {
        console.error('Failed to play audio:', error);
      });
    }
    setIsPlaying(!isPlaying);
  };

  /**
   * Seek to specific time in audio
   * @param value - Array with single time value in seconds
   */
  const handleSeek = (value: number[]) => {
    const audio = audioRef.current;
    if (!audio) return;

    const newTime = value[0];
    audio.currentTime = newTime;
    setCurrentTime(newTime);
  };

  /**
   * Change volume level
   * @param value - Array with single volume value (0-1)
   */
  const handleVolumeChange = (value: number[]) => {
    const newVolume = value[0];
    setVolume(newVolume);
    setPreviousVolume(newVolume);

    // Auto-unmute if volume is increased
    if (newVolume > 0 && isMuted) {
      setIsMuted(false);
    }

    // Auto-mute if volume is set to 0
    if (newVolume === 0 && !isMuted) {
      setIsMuted(true);
    }
  };

  /**
   * Toggle mute state
   * Preserves previous volume level when unmuting
   */
  const toggleMute = () => {
    if (isMuted) {
      // Unmute and restore previous volume (or default to 0.5)
      setIsMuted(false);
      setVolume(previousVolume || 0.5);
    } else {
      // Mute and save current volume
      setPreviousVolume(volume);
      setIsMuted(true);
      setVolume(0);
    }
  };

  return {
    audioRef,
    isPlaying,
    currentTime,
    duration,
    volume,
    isMuted,
    togglePlayPause,
    handleSeek,
    handleVolumeChange,
    toggleMute,
  };
}
