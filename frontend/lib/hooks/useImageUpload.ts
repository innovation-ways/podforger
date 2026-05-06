/**
 * Hook for handling cover image upload
 */

import { useState, useCallback } from 'react';
import { useMutation } from '@tanstack/react-query';

interface ImageUploadState {
  file: File | null;
  preview: string | null;
  error: string | null;
  isUploading: boolean;
  uploadedUrl: string | null;
}

interface ImageUploadResponse {
  url: string;
}

/**
 * Custom hook for cover image upload with validation and preview
 */
export function useImageUpload() {
  const [state, setState] = useState<ImageUploadState>({
    file: null,
    preview: null,
    error: null,
    isUploading: false,
    uploadedUrl: null,
  });

  // Mutation for uploading image to server
  const uploadMutation = useMutation<ImageUploadResponse, Error, File>({
    mutationFn: async (file: File) => {
      const formData = new FormData();
      formData.append('file', file);

      const response = await fetch('/api/v1/f004/podcasts/upload-cover', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.message || 'Failed to upload image');
      }

      return response.json();
    },
    onSuccess: (data) => {
      setState(prev => ({
        ...prev,
        uploadedUrl: data.url,
        isUploading: false,
        error: null,
      }));
    },
    onError: (error) => {
      setState(prev => ({
        ...prev,
        isUploading: false,
        error: error.message || 'Failed to upload image',
      }));
    },
  });

  /**
   * Validate image file
   */
  const validateImage = useCallback((file: File): string | null => {
    // Check file type
    const validTypes = ['image/jpeg', 'image/png', 'image/webp'];
    if (!validTypes.includes(file.type)) {
      return 'Image must be JPEG, PNG, or WebP format';
    }

    // Check file size (max 5MB)
    const maxSize = 5 * 1024 * 1024;
    if (file.size > maxSize) {
      return 'Image must be less than 5MB';
    }

    return null;
  }, []);

  /**
   * Validate image dimensions
   */
  const validateDimensions = useCallback((file: File): Promise<string | null> => {
    return new Promise((resolve) => {
      const img = new Image();
      const url = URL.createObjectURL(file);

      img.onload = () => {
        URL.revokeObjectURL(url);

        // Min 400x400, recommended 1400x1400
        if (img.width < 400 || img.height < 400) {
          resolve('Image must be at least 400x400 pixels');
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
  }, []);

  /**
   * Select and validate image file
   */
  const selectImage = useCallback(async (file: File) => {
    // Basic validation
    const validationError = validateImage(file);
    if (validationError) {
      setState(prev => ({
        ...prev,
        error: validationError,
        file: null,
        preview: null,
      }));
      return;
    }

    // Dimension validation
    const dimensionError = await validateDimensions(file);
    if (dimensionError) {
      setState(prev => ({
        ...prev,
        error: dimensionError,
        file: null,
        preview: null,
      }));
      return;
    }

    // Create preview URL
    const previewUrl = URL.createObjectURL(file);

    setState({
      file,
      preview: previewUrl,
      error: null,
      isUploading: false,
      uploadedUrl: null,
    });
  }, [validateImage, validateDimensions]);

  /**
   * Remove selected image and cleanup preview URL
   */
  const removeImage = useCallback(() => {
    if (state.preview) {
      URL.revokeObjectURL(state.preview);
    }

    setState({
      file: null,
      preview: null,
      error: null,
      isUploading: false,
      uploadedUrl: null,
    });
  }, [state.preview]);

  /**
   * Upload image to server
   */
  const uploadImage = useCallback(async () => {
    if (!state.file) {
      setState(prev => ({ ...prev, error: 'No file selected' }));
      return null;
    }

    setState(prev => ({ ...prev, isUploading: true, error: null }));

    try {
      const result = await uploadMutation.mutateAsync(state.file);
      return result.url;
    } catch (error) {
      // Error handled in mutation callbacks
      return null;
    }
  }, [state.file, uploadMutation]);

  /**
   * Cleanup effect (call this in component unmount)
   */
  const cleanup = useCallback(() => {
    if (state.preview) {
      URL.revokeObjectURL(state.preview);
    }
  }, [state.preview]);

  return {
    file: state.file,
    preview: state.preview,
    error: state.error,
    isUploading: state.isUploading,
    uploadedUrl: state.uploadedUrl,
    selectImage,
    removeImage,
    uploadImage,
    cleanup,
  };
}
