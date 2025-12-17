/**
 * Cover Image Upload Component
 * Handles image file selection, preview, validation, and removal
 */

'use client';

import { useState, useRef, useEffect } from 'react';
import { Upload, X, Image as ImageIcon } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';

interface CoverImageUploadProps {
  value?: File;
  preview?: string;
  onChange: (file: File | null, preview: string | null) => void;
  className?: string;
}

export function CoverImageUpload({ value, preview, onChange, className }: CoverImageUploadProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [error, setError] = useState<string | null>(null);
  const previousPreviewRef = useRef<string | undefined>(undefined);

  // Cleanup previous preview URL when it changes
  useEffect(() => {
    const previousPreview = previousPreviewRef.current;
    if (previousPreview && previousPreview !== preview && previousPreview.startsWith('blob:')) {
      URL.revokeObjectURL(previousPreview);
    }
    previousPreviewRef.current = preview;

    // Cleanup on unmount
    return () => {
      if (previousPreviewRef.current && previousPreviewRef.current.startsWith('blob:')) {
        URL.revokeObjectURL(previousPreviewRef.current);
      }
    };
  }, [preview]);

  const validateImage = (file: File): string | null => {
    const validTypes = ['image/jpeg', 'image/png', 'image/webp'];
    if (!validTypes.includes(file.type)) {
      return 'Image must be JPEG, PNG, or WebP format';
    }

    const maxSize = 5 * 1024 * 1024;
    if (file.size > maxSize) {
      return 'Image must be less than 5MB';
    }

    return null;
  };

  const validateDimensions = (file: File): Promise<string | null> => {
    return new Promise((resolve) => {
      const img = new Image();
      const url = URL.createObjectURL(file);

      img.onload = () => {
        URL.revokeObjectURL(url);
        if (img.width < 100 || img.height < 100) {
          resolve('Image must be at least 100x100 pixels');
        } else {
          resolve(null);
        }
      };

      img.onerror = () => {
        URL.revokeObjectURL(url);
        resolve('Invalid image file');
      };

      img.src = url;
    });
  };

  // Crop image to 400x400 if larger
  const cropImageIfNeeded = (file: File): Promise<{ file: File; previewUrl: string }> => {
    return new Promise((resolve, reject) => {
      const img = new Image();
      const url = URL.createObjectURL(file);

      img.onload = () => {
        URL.revokeObjectURL(url);

        // If image is within acceptable size, return original
        if (img.width <= 400 && img.height <= 400) {
          const previewUrl = URL.createObjectURL(file);
          resolve({ file, previewUrl });
          return;
        }

        // Crop to 400x400 from center
        const canvas = document.createElement('canvas');
        const ctx = canvas.getContext('2d');
        if (!ctx) {
          reject(new Error('Could not get canvas context'));
          return;
        }

        const targetSize = 400;
        canvas.width = targetSize;
        canvas.height = targetSize;

        // Calculate crop area (center crop)
        const sourceSize = Math.min(img.width, img.height);
        const sourceX = (img.width - sourceSize) / 2;
        const sourceY = (img.height - sourceSize) / 2;

        // Draw cropped and resized image
        ctx.drawImage(
          img,
          sourceX, sourceY, sourceSize, sourceSize, // source rectangle
          0, 0, targetSize, targetSize // destination rectangle
        );

        // Convert canvas to blob and create new file
        canvas.toBlob((blob) => {
          if (!blob) {
            reject(new Error('Could not create cropped image'));
            return;
          }
          const croppedFile = new File([blob], file.name, { type: file.type });
          const previewUrl = URL.createObjectURL(blob);
          resolve({ file: croppedFile, previewUrl });
        }, file.type, 0.9);
      };

      img.onerror = () => {
        URL.revokeObjectURL(url);
        reject(new Error('Could not load image for cropping'));
      };

      img.src = url;
    });
  };

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile) {
      await processImage(selectedFile);
    }
  };

  const processImage = async (file: File) => {
    const validationError = validateImage(file);
    if (validationError) {
      setError(validationError);
      onChange(null, null);
      return;
    }

    const dimensionError = await validateDimensions(file);
    if (dimensionError) {
      setError(dimensionError);
      onChange(null, null);
      return;
    }

    try {
      // Crop image if larger than 400x400
      const { file: processedFile, previewUrl } = await cropImageIfNeeded(file);
      setError(null);
      onChange(processedFile, previewUrl);
    } catch (err) {
      setError('Failed to process image');
      onChange(null, null);
    }
  };

  const handleClick = () => {
    fileInputRef.current?.click();
  };

  const handleRemove = () => {
    setError(null);
    onChange(null, null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
  };

  const handleDrop = async (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();

    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile) {
      await processImage(droppedFile);
    }
  };

  const hasImage = !!preview;

  return (
    <div className={cn('space-y-2', className)}>
      <input
        ref={fileInputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        onChange={handleFileSelect}
        className="hidden"
        data-testid="cover-image-file-input"
      />

      {!hasImage ? (
        <div
          onClick={handleClick}
          onDragOver={handleDragOver}
          onDrop={handleDrop}
          className={cn(
            'border-2 border-dashed rounded-lg p-8 text-center cursor-pointer',
            'transition-colors hover:border-primary hover:bg-accent/50',
            'dark:border-gray-700 dark:hover:border-primary',
            error && 'border-red-500 dark:border-red-500'
          )}
          data-testid="cover-image-upload"
        >
          <div className="flex flex-col items-center justify-center gap-3">
            <div className="p-4 rounded-full bg-accent">
              <Upload className="w-8 h-8 text-muted-foreground" />
            </div>
            <div>
              <p className="font-medium">Click to upload or drag and drop</p>
              <p className="text-sm text-muted-foreground mt-1">
                JPEG, PNG, or WebP (max 5MB)
              </p>
              <p className="text-xs text-muted-foreground mt-1">
                Recommended: 1400x1400 pixels (min: 100x100, auto-cropped if larger than 400x400)
              </p>
            </div>
          </div>
        </div>
      ) : (
        <div className="relative" data-testid="cover-image-preview">
          <div className="relative w-full aspect-square rounded-lg overflow-hidden border-2 border-gray-200 dark:border-gray-700">
            <img
              src={preview}
              alt="Podcast cover preview"
              className="w-full h-full object-cover"
            />
          </div>

          <Button
            type="button"
            variant="destructive"
            size="sm"
            className="absolute top-2 right-2"
            onClick={handleRemove}
            data-testid="remove-cover-image"
          >
            <X className="w-4 h-4 mr-1" />
            Remove
          </Button>

          <div className="absolute bottom-2 left-2 right-2 bg-black/60 text-white px-3 py-2 rounded text-xs">
            <div className="flex items-center gap-2">
              <ImageIcon className="w-4 h-4" />
              <span className="truncate">{value?.name || 'Cover image'}</span>
            </div>
          </div>
        </div>
      )}

      {error && (
        <p className="text-sm text-red-500 dark:text-red-400" data-testid="cover-image-error">
          {error}
        </p>
      )}

      {hasImage && !error && (
        <p className="text-xs text-muted-foreground">
          Image selected. You can change it by clicking "Remove" and uploading a new one.
        </p>
      )}
    </div>
  );
}
