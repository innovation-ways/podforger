/**
 * Step 1: Basic Information Component
 *
 * Collects:
 * - Title (1-200 chars)
 * - Description (1-2000 chars)
 * - Language (ISO 639-1)
 * - Category
 * - Topic Keywords
 * - Cover Image (optional)
 * - AI Generation Instructions (F095: descriptionLlm, optional, 0-5000 chars)
 */

'use client';

import React from 'react';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Button } from '@/components/ui/button';
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible';
import { Upload, X, Image as ImageIcon, ChevronDown, ChevronUp, Info } from 'lucide-react';
import type { WizardFormData } from '@/lib/types/wizard';
import { SUPPORTED_LANGUAGES, PODCAST_CATEGORIES } from '@/lib/types/wizard';
import { validateImageFile } from '@/lib/api/wizard-api';

export interface Step1BasicInfoProps {
  formData: WizardFormData;
  onChange: (updates: Partial<WizardFormData>) => void;
  errors?: Record<string, string[]>;
}

export function Step1BasicInfo({
  formData,
  onChange,
  errors = {},
}: Step1BasicInfoProps) {
  const [keywordInput, setKeywordInput] = React.useState('');
  const [isAdvancedOpen, setIsAdvancedOpen] = React.useState(false);

  const handleImageUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const validation = validateImageFile(file);
    if (!validation.valid) {
      alert(validation.error);
      return;
    }

    // Create preview
    const reader = new FileReader();
    reader.onload = (event) => {
      const dataUrl = event.target?.result as string;
      const base64 = dataUrl.split(',')[1];
      onChange({
        coverImageData: base64,
        coverImagePreview: dataUrl,
      });
    };
    reader.readAsDataURL(file);
  };

  const handleRemoveImage = () => {
    onChange({
      coverImageData: undefined,
      coverImagePreview: undefined,
    });
  };

  const handleAddKeyword = () => {
    const keyword = keywordInput.trim();
    if (keyword && !formData.topicKeywords?.includes(keyword)) {
      onChange({
        topicKeywords: [...(formData.topicKeywords || []), keyword],
      });
      setKeywordInput('');
    }
  };

  const handleRemoveKeyword = (keyword: string) => {
    onChange({
      topicKeywords: formData.topicKeywords?.filter((k) => k !== keyword) || [],
    });
  };

  return (
    <div className="space-y-6">
      {/* Title */}
      <div className="space-y-2">
        <Label htmlFor="title">
          Podcast Title <span className="text-red-500">*</span>
        </Label>
        <Input
          id="title"
          value={formData.title}
          onChange={(e) => onChange({ title: e.target.value })}
          placeholder="e.g., Tech News Daily"
          maxLength={200}
          aria-required="true"
          aria-invalid={!!errors.title}
          aria-describedby={errors.title ? 'title-error' : undefined}
        />
        <div className="flex justify-between text-xs text-gray-500">
          <span>
            {formData.title.length} / 200 characters
          </span>
        </div>
        {errors.title && (
          <p id="title-error" className="text-sm text-red-600">
            {errors.title[0]}
          </p>
        )}
      </div>

      {/* Description */}
      <div className="space-y-2">
        <Label htmlFor="description">
          Description <span className="text-red-500">*</span>
        </Label>
        <Textarea
          id="description"
          value={formData.description}
          onChange={(e) => onChange({ description: e.target.value })}
          placeholder="Describe your podcast... What topics will you cover? Who is your target audience?"
          rows={5}
          maxLength={2000}
          aria-required="true"
          aria-invalid={!!errors.description}
          aria-describedby={errors.description ? 'description-error' : undefined}
        />
        <div className="flex justify-between text-xs text-gray-500">
          <span>
            {formData.description.length} / 2000 characters
          </span>
        </div>
        {errors.description && (
          <p id="description-error" className="text-sm text-red-600">
            {errors.description[0]}
          </p>
        )}
      </div>

      {/* Language and Category Row */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Language */}
        <div className="space-y-2">
          <Label htmlFor="language">
            Language <span className="text-red-500">*</span>
          </Label>
          <Select value={formData.language} onValueChange={(value) => onChange({ language: value })}>
            <SelectTrigger id="language" aria-required="true">
              <SelectValue placeholder="Select language" />
            </SelectTrigger>
            <SelectContent>
              {SUPPORTED_LANGUAGES.map((lang) => (
                <SelectItem key={lang.code} value={lang.code}>
                  {lang.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          {errors.language && (
            <p className="text-sm text-red-600">{errors.language[0]}</p>
          )}
        </div>

        {/* Category */}
        <div className="space-y-2">
          <Label htmlFor="category">
            Category <span className="text-red-500">*</span>
          </Label>
          <Select value={formData.category} onValueChange={(value) => onChange({ category: value })}>
            <SelectTrigger id="category" aria-required="true">
              <SelectValue placeholder="Select category" />
            </SelectTrigger>
            <SelectContent>
              {PODCAST_CATEGORIES.map((cat) => (
                <SelectItem key={cat} value={cat}>
                  {cat}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          {errors.category && (
            <p className="text-sm text-red-600">{errors.category[0]}</p>
          )}
        </div>
      </div>

      {/* Topic Keywords */}
      <div className="space-y-2">
        <Label htmlFor="keywords">
          Topic Keywords <span className="text-red-500">*</span>
        </Label>
        <p className="text-sm text-gray-600">
          Add keywords to help find relevant content for your episodes
        </p>
        <div className="flex gap-2">
          <Input
            id="keywords"
            value={keywordInput}
            onChange={(e) => setKeywordInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') {
                e.preventDefault();
                handleAddKeyword();
              }
            }}
            placeholder="e.g., artificial intelligence"
          />
          <Button type="button" onClick={handleAddKeyword} variant="outline">
            Add
          </Button>
        </div>
        {(formData.topicKeywords?.length ?? 0) > 0 && (
          <div className="flex flex-wrap gap-2 mt-2">
            {formData.topicKeywords?.map((keyword) => (
              <span
                key={keyword}
                className="inline-flex items-center gap-1 px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm"
              >
                {keyword}
                <button
                  type="button"
                  onClick={() => handleRemoveKeyword(keyword)}
                  className="hover:bg-blue-200 rounded-full p-0.5"
                  aria-label={`Remove ${keyword}`}
                >
                  <X className="w-3 h-3" />
                </button>
              </span>
            ))}
          </div>
        )}
        {errors.topicKeywords && (
          <p className="text-sm text-red-600">{errors.topicKeywords[0]}</p>
        )}
      </div>

      {/* Cover Image */}
      <div className="space-y-2">
        <Label htmlFor="coverImage">Cover Image (Optional)</Label>
        <p className="text-sm text-gray-600">
          Upload a square image (JPEG, PNG, or WebP, max 4MB)
        </p>
        {formData.coverImagePreview ? (
          <div className="relative w-48 h-48 border-2 border-gray-300 rounded-lg overflow-hidden">
            <img
              src={formData.coverImagePreview}
              alt="Podcast cover"
              className="w-full h-full object-cover"
            />
            <button
              type="button"
              onClick={handleRemoveImage}
              className="absolute top-2 right-2 p-1 bg-red-600 text-white rounded-full hover:bg-red-700"
              aria-label="Remove cover image"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        ) : (
          <label
            htmlFor="coverImage"
            className="flex flex-col items-center justify-center w-48 h-48 border-2 border-dashed border-gray-300 rounded-lg cursor-pointer hover:border-blue-500 hover:bg-blue-50 dark:hover:bg-blue-950 transition-colors"
          >
            <ImageIcon className="w-12 h-12 text-gray-400 mb-2" />
            <span className="text-sm text-gray-600 dark:text-gray-400">Click to upload</span>
            <input
              id="coverImage"
              type="file"
              accept="image/jpeg,image/png,image/webp"
              onChange={handleImageUpload}
              className="hidden"
            />
          </label>
        )}
      </div>

      {/* F095: Advanced Settings - Collapsible Section */}
      <Collapsible open={isAdvancedOpen} onOpenChange={setIsAdvancedOpen}>
        <CollapsibleTrigger asChild>
          <Button
            type="button"
            variant="ghost"
            className="flex w-full items-center justify-between p-4 rounded-lg border border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors"
          >
            <span className="font-medium text-gray-700 dark:text-gray-300">
              Advanced Settings
            </span>
            {isAdvancedOpen ? (
              <ChevronUp className="w-5 h-5 text-gray-500" />
            ) : (
              <ChevronDown className="w-5 h-5 text-gray-500" />
            )}
          </Button>
        </CollapsibleTrigger>
        <CollapsibleContent className="mt-4 space-y-4">
          {/* AI Generation Instructions (descriptionLlm) */}
          <div className="space-y-2">
            <Label htmlFor="descriptionLlm">
              AI Generation Instructions
            </Label>

            {/* Info Box */}
            <div className="flex items-start gap-2 p-3 rounded-lg bg-blue-50 dark:bg-blue-950 border border-blue-200 dark:border-blue-800">
              <Info className="w-4 h-4 text-blue-600 dark:text-blue-400 mt-0.5 flex-shrink-0" />
              <p className="text-sm text-blue-700 dark:text-blue-300">
                Private instructions for AI episode generation. This content is only visible to you
                and will never be shown to subscribers or in public views.
              </p>
            </div>

            <Textarea
              id="descriptionLlm"
              aria-label="AI Generation Instructions"
              value={formData.descriptionLlm || ''}
              onChange={(e) => onChange({ descriptionLlm: e.target.value })}
              placeholder="Add specific instructions for AI generation, such as preferred tone, style guidelines, topics to emphasize or avoid, example phrases, or any other guidance for content creation..."
              rows={6}
              maxLength={5000}
              className="resize-y min-h-[120px]"
            />
            <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400">
              <span>Optional - helps customize AI-generated content</span>
              <span>
                {(formData.descriptionLlm || '').length} / 5000 characters
              </span>
            </div>
            {errors.descriptionLlm && (
              <p className="text-sm text-red-600 dark:text-red-400">
                {errors.descriptionLlm[0]}
              </p>
            )}
          </div>
        </CollapsibleContent>
      </Collapsible>
    </div>
  );
}
