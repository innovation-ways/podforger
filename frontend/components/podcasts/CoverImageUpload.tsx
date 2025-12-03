/**
 * CoverImageUpload Component (F058)
 *
 * Drag-and-drop image upload with crop tool
 * Features: File validation, crop modal, preview
 * Stores image directly to database via F058 endpoint
 */

'use client';

import { useState, useRef } from 'react';
import { Upload, Image as ImageIcon, X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog';
import ReactCrop, { type Crop, centerCrop, makeAspectCrop } from 'react-image-crop';
import { useUploadPodcastCover } from '@/lib/hooks/usePodcasts';
import { toast } from 'sonner';
import 'react-image-crop/dist/ReactCrop.css';

interface CoverImageUploadProps {
  podcastId: number;
  currentImageUrl?: string | null;
  onUploadComplete?: () => void;
}

export function CoverImageUpload({ podcastId, currentImageUrl, onUploadComplete }: CoverImageUploadProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadedSuccessfully, setUploadedSuccessfully] = useState(false);
  const [showCropModal, setShowCropModal] = useState(false);
  const [crop, setCrop] = useState<Crop>();
  const [imageSrc, setImageSrc] = useState<string>('');
  const fileInputRef = useRef<HTMLInputElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);
  const uploadCoverImage = useUploadPodcastCover(podcastId);

  // Validate file type and size
  const validateFile = (file: File): boolean => {
    const validTypes = ['image/jpeg', 'image/png', 'image/webp'];
    const maxSize = 5 * 1024 * 1024; // 5MB

    if (!validTypes.includes(file.type)) {
      alert('Please upload a JPG, PNG, or WebP image');
      return false;
    }

    if (file.size > maxSize) {
      alert('Image must be less than 5MB');
      return false;
    }

    return true;
  };

  // Handle file selection
  const handleFileSelect = (file: File) => {
    if (!validateFile(file)) return;

    setSelectedFile(file);
    const reader = new FileReader();
    reader.onload = () => {
      setImageSrc(reader.result as string);
      setShowCropModal(true);
    };
    reader.readAsDataURL(file);
  };

  // Drag and drop handlers
  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);

    const file = e.dataTransfer.files[0];
    if (file) {
      handleFileSelect(file);
    }
  };

  // File input handler
  const handleFileInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      handleFileSelect(file);
    }
  };

  // Initialize crop when image loads
  const onImageLoad = (e: React.SyntheticEvent<HTMLImageElement>) => {
    const { width, height } = e.currentTarget;
    const crop = centerCrop(
      makeAspectCrop(
        {
          unit: '%',
          width: 90,
        },
        1, // Square aspect ratio
        width,
        height
      ),
      width,
      height
    );
    setCrop(crop);
  };

  // Handle crop completion
  const handleCropComplete = async () => {
    if (!selectedFile || !crop || !imageRef.current) return;

    try {
      // Upload the image directly to database via F058 endpoint
      await uploadCoverImage.mutateAsync(selectedFile);

      setShowCropModal(false);
      setUploadedSuccessfully(true);

      // Notify parent component of successful upload
      if (onUploadComplete) {
        onUploadComplete();
      }

      // Toast is handled by the mutation hook
    } catch (error) {
      console.error('Upload failed:', error);
      // Error toast is handled by the mutation hook
    }
  };

  const handleCancelCrop = () => {
    setShowCropModal(false);
    setSelectedFile(null);
    setImageSrc('');
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  // Build the cover image URL from the F058 API endpoint
  const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
  // Add timestamp to bust cache when successfully uploaded
  const cacheBuster = uploadedSuccessfully ? `?t=${Date.now()}` : '';
  const coverImageUrl = `${API_BASE_URL}/api/v1/podcasts/${podcastId}/cover${cacheBuster}`;

  // Determine what image to display:
  // 1. If we just uploaded successfully, use the API endpoint with cache busting
  // 2. If parent provided a currentImageUrl, use that (for existing covers)
  // 3. If neither, no image to display yet (show upload prompt)
  const displayImage = uploadedSuccessfully ? coverImageUrl : currentImageUrl;

  return (
    <div className="space-y-3">
      {/* Upload Area */}
      <div
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={`
          relative rounded-xl p-5 transition-all duration-300 cursor-pointer
          ${isDragging
            ? 'border-2 border-primary bg-primary/5 shadow-lg shadow-primary/10'
            : 'border-2 border-dashed border-border/50 hover:border-primary/50 hover:bg-secondary/30'
          }
        `}
        onClick={() => !displayImage && fileInputRef.current?.click()}
      >
        {displayImage ? (
          // Preview
          <div className="flex items-center gap-5">
            <div className="relative group">
              <img
                src={displayImage}
                alt="Cover preview"
                className="w-24 h-24 rounded-xl object-cover shadow-lg ring-2 ring-border/50"
              />
              <div className="absolute inset-0 rounded-xl bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
                <Upload className="w-6 h-6 text-white" />
              </div>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold text-foreground">
                Cover image uploaded
              </p>
              <p className="text-xs text-muted-foreground mt-1">
                Click the image or button to change
              </p>
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={(e) => {
                e.stopPropagation();
                fileInputRef.current?.click();
              }}
              className="rounded-xl border-border/50 hover:border-primary hover:bg-primary/5"
            >
              <Upload className="w-4 h-4 mr-2" />
              Change
            </Button>
          </div>
        ) : (
          // Upload prompt
          <div className="text-center py-4">
            <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-primary/10 mb-4">
              <ImageIcon className="w-7 h-7 text-primary" />
            </div>
            <p className="text-sm font-semibold text-foreground mb-1">
              Drag & drop your cover art
            </p>
            <p className="text-xs text-muted-foreground mb-4">
              or click anywhere to browse files
            </p>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={(e) => {
                e.stopPropagation();
                fileInputRef.current?.click();
              }}
              className="rounded-xl border-border/50 hover:border-primary hover:bg-primary/5"
            >
              <Upload className="w-4 h-4 mr-2" />
              Browse Files
            </Button>
          </div>
        )}

        <input
          ref={fileInputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          className="hidden"
          onChange={handleFileInputChange}
        />
      </div>

      <p className="text-xs text-muted-foreground">
        Supported formats: JPG, PNG, WebP (max 5MB, recommended 1024x1024)
      </p>

      {/* Crop Modal */}
      <Dialog open={showCropModal} onOpenChange={setShowCropModal}>
        <DialogContent className="max-w-3xl">
          <DialogHeader>
            <DialogTitle>Crop Your Image</DialogTitle>
          </DialogHeader>

          <div className="space-y-4">
            {imageSrc && (
              <div className="max-h-[60vh] overflow-auto">
                <ReactCrop
                  crop={crop}
                  onChange={(c) => setCrop(c)}
                  aspect={1}
                  className="max-w-full"
                >
                  <img
                    ref={imageRef}
                    src={imageSrc}
                    alt="Crop preview"
                    onLoad={onImageLoad}
                    className="max-w-full"
                  />
                </ReactCrop>
              </div>
            )}
            <p className="text-sm text-slate-600 dark:text-slate-400">
              Adjust the crop area to select the portion of your image you want to use.
              The image will be cropped to a square (1:1 aspect ratio).
            </p>
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={handleCancelCrop}>
              <X className="w-4 h-4 mr-2" />
              Cancel
            </Button>
            <Button
              type="button"
              onClick={handleCropComplete}
              className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
            >
              Save Cropped Image
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
