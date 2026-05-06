/**
 * ScriptDisplay Component
 *
 * F093: Episode Segment Enhancement
 * Enhanced script display that replaces "Speaker X:" with actual caster names.
 * Caster names are styled bold with accent color.
 */

'use client';

import { useMemo } from 'react';
import type { CasterInfo } from '@/lib/types/episode';

interface ScriptDisplayProps {
  scriptText: string;
  participatingCasters: number[] | null;
  casters: Record<string, CasterInfo>;
}

interface ParsedLine {
  key: number;
  speakerName: string | null;
  content: string;
  hasSpeaker: boolean;
}

export function ScriptDisplay({
  scriptText,
  participatingCasters,
  casters,
}: ScriptDisplayProps) {
  // Parse and enhance script with caster names
  const enhancedScript: ParsedLine[] = useMemo(() => {
    if (!scriptText) return [];

    // Map Speaker X to caster names
    const speakerMap: Record<string, string> = {};
    if (participatingCasters && participatingCasters.length > 0) {
      participatingCasters.forEach((casterId, index) => {
        const speakerKey = `Speaker ${index + 1}`;
        const caster = casters[String(casterId)];
        if (caster) {
          speakerMap[speakerKey] = caster.casterName || speakerKey;
        }
      });
    }

    // Split script into lines and parse speaker prefixes
    const lines = scriptText.split('\n');
    return lines.map((line, lineIndex) => {
      // Match "Speaker X:" at the start of a line
      const speakerMatch = line.match(/^(Speaker \d+):\s*/);

      if (speakerMatch) {
        const speakerKey = speakerMatch[1];
        const casterName = speakerMap[speakerKey] || speakerKey;
        const restOfLine = line.substring(speakerMatch[0].length);

        return {
          key: lineIndex,
          speakerName: casterName,
          content: restOfLine,
          hasSpeaker: true,
        };
      }

      return {
        key: lineIndex,
        speakerName: null,
        content: line,
        hasSpeaker: false,
      };
    });
  }, [scriptText, participatingCasters, casters]);

  return (
    <div className="space-y-2 text-sm leading-relaxed" data-testid="script-display">
      {enhancedScript.map((line) => (
        <p key={line.key} className={line.content.trim() === '' ? 'h-2' : ''}>
          {line.hasSpeaker && (
            <span className="font-bold text-primary">{line.speakerName}: </span>
          )}
          {line.content}
        </p>
      ))}
    </div>
  );
}
