/**
 * Waveform Component
 * Canvas-based audio waveform visualization for decorative purposes
 * Audio-First Editorial design aesthetic
 */

'use client';

import { useEffect, useRef } from 'react';

interface WaveformProps {
  color?: string;
  opacity?: number;
  height?: number;
  animated?: boolean;
  className?: string;
}

export function Waveform({
  color = 'var(--color-accent-primary, #6366f1)',
  opacity = 0.3,
  height = 60,
  animated = true,
  className = ''
}: WaveformProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // Set canvas size with device pixel ratio for sharp rendering
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = height * dpr;
    ctx.scale(dpr, dpr);

    const barCount = 50;
    const barWidth = rect.width / barCount;
    let animationFrame: number;

    const drawWaveform = (time: number) => {
      // Clear canvas
      ctx.clearRect(0, 0, rect.width, height);
      ctx.fillStyle = color;
      ctx.globalAlpha = opacity;

      // Draw waveform bars
      for (let i = 0; i < barCount; i++) {
        // Calculate bar height with animation
        const barHeight = animated
          ? (Math.sin(time * 0.002 + i * 0.3) + 1) * (height / 3) + 10
          : Math.random() * (height / 2) + 10;

        const x = i * barWidth;
        const y = (height - barHeight) / 2;

        // Draw bar with small gap
        ctx.fillRect(x, y, barWidth - 2, barHeight);
      }

      // Continue animation if enabled
      if (animated) {
        animationFrame = requestAnimationFrame(drawWaveform);
      }
    };

    // Start animation
    drawWaveform(0);

    // Cleanup
    return () => {
      if (animated && animationFrame) {
        cancelAnimationFrame(animationFrame);
      }
    };
  }, [color, opacity, height, animated]);

  return (
    <canvas
      ref={canvasRef}
      className={`waveform ${className}`}
      style={{ width: '100%', height: `${height}px`, display: 'block' }}
      aria-hidden="true"
    />
  );
}
