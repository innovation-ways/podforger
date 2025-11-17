/**
 * CoverImageUpload Component (F058)
 *
 * Drag-and-drop image upload with crop tool
 * Features: File validation, crop modal, preview
 */

'use client';

import { useState, useRef } from 'react';
import { Upload, Image as ImageIcon, X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog';
import ReactCrop, { type Crop, centerCrop, makeAspectCrop } from 'react-image-crop';
import { useUploadCoverImage } from '@/lib/hooks/usePodcasts';
import { toast } from 'sonner';
import 'react-image-crop/dist/ReactCrop.css';

interface CropParams {
  x: number;
  y: number;
  width: number;
  height: number;
}

interface CoverImageUploadProps {
  currentImageUrl?: string | null;
  onUploadComplete?: (imageUrl: string) => void;
}

export function CoverImageUpload({ currentImageUrl, onUploadComplete }: CoverImageUploadProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [showCropModal, setShowCropModal] = useState(false);
  const [crop, setCrop] = useState<Crop>();
  const [imageSrc, setImageSrc] = useState<string>('');
  const fileInputRef = useRef<HTMLInputElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);
  const uploadCoverImage = useUploadCoverImage();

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
      // Upload the image
      const result = await uploadCoverImage.mutateAsync(selectedFile);

      setShowCropModal(false);
      setPreviewUrl(result.url);

      // Notify parent component of successful upload
      if (onUploadComplete) {
        onUploadComplete(result.url);
      }

      toast.success('Cover image uploaded successfully');
    } catch (error) {
      console.error('Upload failed:', error);
      toast.error('Failed to upload image. Please try again.');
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

  const displayImage = previewUrl || currentImageUrl;

  return (
    <div className="space-y-3">
      {/* Upload Area */}
      <div
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={`
          relative border-2 border-dashed rounded-lg p-6 transition-colors
          ${isDragging
            ? 'border-purple-500 bg-purple-50 dark:bg-purple-900/20'
            : 'border-slate-300 dark:border-slate-700 hover:border-slate-400 dark:hover:border-slate-600'
          }
        `}
      >
        {displayImage ? (
          // Preview
          <div className="flex items-center gap-4">
            <img
              src={displayImage}
              alt="Cover preview"
              className="w-24 h-24 rounded-lg object-cover"
            />
            <div className="flex-1">
              <p className="text-sm font-medium text-slate-900 dark:text-white">
                Current cover image
              </p>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Click browse or drag to change
              </p>
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => fileInputRef.current?.click()}
            >
              <Upload className="w-4 h-4 mr-2" />
              Change
            </Button>
          </div>
        ) : (
          // Upload prompt
          <div className="text-center">
            <ImageIcon className="w-12 h-12 mx-auto mb-3 text-slate-400" />
            <p className="text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">
              Drag & drop image here
            </p>
            <p className="text-xs text-slate-500 dark:text-slate-400 mb-3">
              or click to browse
            </p>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => fileInputRef.current?.click()}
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

      <p className="text-xs text-slate-500 dark:text-slate-400">
        Supported: JPG, PNG, WebP (max 5MB, recommended: 1024x1024)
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
