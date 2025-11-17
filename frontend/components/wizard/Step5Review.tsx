/**
 * Step 5: Review & Submit Component
 *
 * Shows a complete summary of all wizard data before submission
 */

'use client';

import React from 'react';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Separator } from '@/components/ui/separator';
import {
  FileText,
  Globe,
  Tag,
  Users,
  Clock,
  Calendar,
  Image as ImageIcon,
} from 'lucide-react';
import type { WizardFormData, ContentAreaResponse, CasterReference } from '@/lib/types/wizard';
import { getDayName } from '@/lib/utils/date-utils';
import { SUPPORTED_LANGUAGES, PODCAST_CATEGORIES } from '@/lib/types/wizard';

export interface Step5ReviewProps {
  formData: WizardFormData;
  contentAreas: ContentAreaResponse[];
  casters: CasterReference[];
}

export function Step5Review({
  formData,
  contentAreas,
  casters,
}: Step5ReviewProps) {
  const language = SUPPORTED_LANGUAGES.find((l) => l.code === formData.language);
  const selectedContentAreas = contentAreas.filter((ca) =>
    formData.contentAreaIds?.includes(ca.contentAreaId)
  );
  const host = casters.find((c) => c.casterRefId === formData.hostId);
  const guests = casters.filter((c) => formData.guestIds?.includes(c.casterRefId));

  // Check if segmentMix is in new format
  const segmentMix = formData.segmentMix;
  const segments = 'segments' in segmentMix ? segmentMix.segments : null;
  const enabledSegments: Array<{ name: string; duration: number }> = [];
  if (segments) {
    if (segments.introSegment?.enabled) {
      enabledSegments.push({ name: 'Intro', duration: segments.introSegment.targetDuration });
    }
    if (segments.newsSegment?.enabled) {
      enabledSegments.push({ name: 'News', duration: segments.newsSegment.targetDuration });
    }
    segments.topicSegments.forEach((seg, idx) => {
      if (seg.enabled) {
        enabledSegments.push({ name: `Topic ${idx + 1}`, duration: seg.targetDuration });
      }
    });
    if (segments.outroSegment?.enabled) {
      enabledSegments.push({ name: 'Outro', duration: segments.outroSegment.targetDuration });
    }
  }

  const totalContentDuration = enabledSegments.reduce(
    (sum, seg) => sum + seg.duration,
    0
  );

  const getFrequencyLabel = () => {
    switch (formData.episodeFrequency) {
      case 'daily':
        return 'Daily';
      case 'weekly':
        return `Weekly (${
          formData.publicationSchedule?.dayOfWeek
            ? getDayName(formData.publicationSchedule.dayOfWeek)
            : ''
        })`;
      case 'weekly_custom':
        return `Weekly (Custom days)`;
      case 'monthly':
        return `Monthly (Day ${formData.publicationSchedule?.dayOfMonth || 1})`;
      case 'manual':
        return 'Manual (on-demand)';
      default:
        return formData.episodeFrequency;
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <h3 className="font-semibold text-blue-900 mb-2">Ready to Create</h3>
        <p className="text-sm text-blue-800">
          Review the details below and click "Create Podcast" to finish setup.
        </p>
      </div>

      {/* Basic Information */}
      <Card className="p-6">
        <div className="flex items-center gap-2 mb-4">
          <FileText className="w-5 h-5 text-gray-600" />
          <h3 className="text-lg font-semibold">Basic Information</h3>
        </div>

        <div className="space-y-4">
          <div className="flex gap-4">
            {formData.coverImagePreview ? (
              <img
                src={formData.coverImagePreview}
                alt="Podcast cover"
                className="w-24 h-24 rounded-lg object-cover border-2 border-gray-200"
              />
            ) : (
              <div className="w-24 h-24 rounded-lg border-2 border-dashed border-gray-300 flex items-center justify-center bg-gray-50">
                <ImageIcon className="w-8 h-8 text-gray-400" />
              </div>
            )}
            <div className="flex-1">
              <h4 className="text-xl font-bold text-gray-900">
                {formData.title}
              </h4>
              <p className="text-sm text-gray-600 mt-2 line-clamp-3">
                {formData.description}
              </p>
            </div>
          </div>

          <Separator />

          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="text-gray-600">Language:</span>{' '}
              <span className="font-medium">{language?.name}</span>
            </div>
            <div>
              <span className="text-gray-600">Category:</span>{' '}
              <span className="font-medium">{formData.category}</span>
            </div>
          </div>

          {(formData.topicKeywords?.length ?? 0) > 0 && (
            <div>
              <span className="text-sm text-gray-600 block mb-2">
                Topic Keywords:
              </span>
              <div className="flex flex-wrap gap-2">
                {formData.topicKeywords?.map((keyword) => (
                  <Badge key={keyword} variant="secondary">
                    {keyword}
                  </Badge>
                ))}
              </div>
            </div>
          )}
        </div>
      </Card>

      {/* Content Areas */}
      <Card className="p-6">
        <div className="flex items-center gap-2 mb-4">
          <Tag className="w-5 h-5 text-gray-600" />
          <h3 className="text-lg font-semibold">Content Areas</h3>
        </div>

        <div className="flex flex-wrap gap-2">
          {selectedContentAreas.map((area) => (
            <Badge key={area.contentAreaId} variant="outline" className="px-3 py-1">
              {area.name}
            </Badge>
          ))}
        </div>
      </Card>

      {/* Casters */}
      <Card className="p-6">
        <div className="flex items-center gap-2 mb-4">
          <Users className="w-5 h-5 text-gray-600" />
          <h3 className="text-lg font-semibold">Hosts & Guests</h3>
        </div>

        <div className="space-y-4">
          {host && (
            <div>
              <div className="text-sm font-medium text-gray-600 mb-2">
                Host:
              </div>
              <div className="flex items-center gap-3">
                <Avatar className="w-12 h-12">
                  <AvatarImage src={host.avatarUrl} alt={host.casterName} />
                  <AvatarFallback>
                    {host.casterName.substring(0, 2).toUpperCase()}
                  </AvatarFallback>
                </Avatar>
                <div>
                  <div className="font-medium">{host.casterName}</div>
                  <div className="text-sm text-gray-600">{host.casterBio}</div>
                </div>
              </div>
            </div>
          )}

          {guests.length > 0 && (
            <div>
              <div className="text-sm font-medium text-gray-600 mb-2">
                Guests ({guests.length}):
              </div>
              <div className="space-y-2">
                {guests.map((guest) => (
                  <div key={guest.casterRefId} className="flex items-center gap-3">
                    <Avatar className="w-10 h-10">
                      <AvatarImage src={guest.avatarUrl} alt={guest.casterName} />
                      <AvatarFallback>
                        {guest.casterName.substring(0, 2).toUpperCase()}
                      </AvatarFallback>
                    </Avatar>
                    <div className="text-sm">
                      <div className="font-medium">{guest.casterName}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </Card>

      {/* Episode Configuration */}
      <Card className="p-6">
        <div className="flex items-center gap-2 mb-4">
          <Clock className="w-5 h-5 text-gray-600" />
          <h3 className="text-lg font-semibold">Episode Configuration</h3>
        </div>

        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="text-gray-600">Target Duration:</span>{' '}
              <span className="font-medium">
                {formData.targetDurationMinutes} minutes
              </span>
            </div>
            <div>
              <span className="text-gray-600">Content Duration:</span>{' '}
              <span className="font-medium">{totalContentDuration} minutes</span>
            </div>
          </div>

          <div>
            <div className="text-sm text-gray-600 mb-2">Segments:</div>
            <div className="flex flex-wrap gap-2">
              {enabledSegments.map((segment) => (
                <Badge key={segment.name} variant="outline">
                  {segment.name}: {segment.duration} min
                </Badge>
              ))}
            </div>
          </div>

          <Separator />

          <div className="flex items-center gap-2">
            <Calendar className="w-4 h-4 text-gray-600" />
            <span className="text-sm">
              <span className="text-gray-600">Frequency:</span>{' '}
              <span className="font-medium">{getFrequencyLabel()}</span>
            </span>
          </div>

          {formData.episodeFrequency !== 'manual' &&
            formData.publicationSchedule && (
              <div className="text-sm">
                <span className="text-gray-600">Publish at:</span>{' '}
                <span className="font-medium">
                  {formData.publicationSchedule.timeOfDay} (
                  {formData.publicationSchedule.timezone})
                </span>
              </div>
            )}
        </div>
      </Card>
    </div>
  );
}
