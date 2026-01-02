/**
 * Step 1: Basic Info - Title, Description, AI Generation Instructions, Language, Cover Image
 * Updated to restrict language selection to English only
 * F095: Added descriptionLlm field for private AI generation instructions
 */

'use client';

import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { CoverImageUpload } from './CoverImageUpload';
import { LANGUAGE_OPTIONS } from '@/lib/types/wizard';
import { toast } from 'sonner';

interface BasicInfoStepProps {
  data: {
    title: string;
    description: string;
    descriptionLlm?: string;
    language: string;
    coverImageFile?: File;
    coverImagePreview?: string;
  };
  onChange: (field: string, value: any) => void;
  errors: Record<string, string>;
  onBlur?: (field: string) => void;
}

export function BasicInfoStep({ data, onChange, errors, onBlur }: BasicInfoStepProps) {
  const titleLength = data.title.length;
  const descriptionLength = data.description.length;
  const descriptionLlmLength = (data.descriptionLlm || '').length;

  const handleCoverImageChange = (file: File | null, preview: string | null) => {
    onChange('coverImageFile', file || undefined);
    onChange('coverImagePreview', preview || undefined);
  };

  return (
    <div className="space-y-6" >
      {/* Title */}
      <div>
        <Label htmlFor="title">
          Title <span className="text-red-500">*</span>
        </Label>
        <Input
          id="title"
          name="title"
          value={data.title}
          onChange={(e) => onChange('title', e.target.value)}
          onBlur={() => onBlur?.('title')}
          placeholder="My Awesome Podcast"
          className={errors.title ? 'border-red-500' : ''}
          data-testid="title-input"
        />
        <div className="flex justify-between mt-1">
          {errors.title && (
            <span className="text-sm text-red-500" data-testid="title-error">
              {errors.title}
            </span>
          )}
          <span className="text-sm text-muted-foreground ml-auto" data-testid="title-counter">
            {titleLength} / 100
          </span>
        </div>
      </div>

      {/* Description */}
      <div>
        <Label htmlFor="description">
          Description <span className="text-red-500">*</span>
        </Label>
        <Textarea
          id="description"
          name="description"
          value={data.description}
          onChange={(e) => onChange('description', e.target.value)}
          onBlur={() => onBlur?.('description')}
          placeholder="Describe your podcast..."
          rows={4}
          className={errors.description ? 'border-red-500' : ''}
          data-testid="description-input"
        />
        <div className="flex justify-between mt-1">
          {errors.description && (
            <span className="text-sm text-red-500" data-testid="description-error">
              {errors.description}
            </span>
          )}
          <span className="text-sm text-muted-foreground ml-auto" data-testid="description-counter">
            {descriptionLength} / 500
          </span>
        </div>
      </div>

      {/* AI Generation Instructions (F095: descriptionLlm) */}
      <div>
        <Label htmlFor="descriptionLlm">
          AI Generation Instructions
        </Label>
        <p className="text-sm text-muted-foreground mb-2">
          Private instructions for AI episode generation. This content is only visible to you
          and will never be shown to subscribers or in public views. Use it to tell podforger
          how you want the podcast to sound like and what kind of content you prefer to listen to.
        </p>
        <Textarea
          id="descriptionLlm"
          name="descriptionLlm"
          value={data.descriptionLlm || ''}
          onChange={(e) => onChange('descriptionLlm', e.target.value)}
          placeholder="E.g., Focus on breaking news, use a conversational tone, avoid technical jargon..."
          rows={4}
          maxLength={5000}
          className={errors.descriptionLlm ? 'border-red-500' : ''}
          data-testid="description-llm-input"
        />
        <div className="flex justify-between mt-1">
          {errors.descriptionLlm && (
            <span className="text-sm text-red-500" data-testid="description-llm-error">
              {errors.descriptionLlm}
            </span>
          )}
          <span className="text-sm text-muted-foreground ml-auto" data-testid="description-llm-counter">
            {descriptionLlmLength} / 5000
          </span>
        </div>
      </div>

      {/* Language */}
      <div>
        <Label htmlFor="language">
          Language <span className="text-red-500">*</span>
        </Label>
        <select
          id="language"
          name="language"
          value={data.language}
          onChange={(e) => {
            const value = e.target.value;
            if (value !== 'en') {
              toast.info(
                'Currently only English is supported. Register to our newsletter to know when other languages are available.',
                { duration: 4000 }
              );
              onChange('language', 'en');
            } else {
              onChange('language', value);
            }
          }}
          onBlur={() => onBlur?.('language')}
          className="flex h-10 w-full items-center justify-between rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
          data-testid="language-select"
          aria-label="Language"
        >
          {LANGUAGE_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}{option.value !== 'en' ? ' (coming soon)' : ''}
            </option>
          ))}
        </select>
        {errors.language && (
          <p className="text-sm text-red-500 mt-1" data-testid="language-error">
            {errors.language}
          </p>
        )}
      </div>

      {/* Cover Image */}
      <div>
        <Label>Cover Image (optional)</Label>
        <CoverImageUpload
          value={data.coverImageFile}
          preview={data.coverImagePreview}
          onChange={handleCoverImageChange}
        />
      </div>
    </div>
  );
}
