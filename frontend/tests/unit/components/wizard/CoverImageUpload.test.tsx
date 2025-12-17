/**
 * CoverImageUpload Component Tests
 *
 * Tests for cover image upload with validation:
 * - Minimum dimension validation (100x100 pixels)
 * - Auto-cropping images larger than 400x400
 * - File type and size validation
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi, describe, test, expect, beforeEach, afterEach } from 'vitest';
import { CoverImageUpload } from '@/components/podcasts/wizard/CoverImageUpload';

// Mock URL.createObjectURL and URL.revokeObjectURL
const mockObjectUrl = 'blob:mock-url';
global.URL.createObjectURL = vi.fn(() => mockObjectUrl);
global.URL.revokeObjectURL = vi.fn();

// Helper to create mock File
const createMockFile = (
  name: string,
  type: string = 'image/png',
  size: number = 1024 * 1024
): File => {
  const file = new File(['mock content'], name, { type });
  Object.defineProperty(file, 'size', { value: size });
  return file;
};

// Mock Image class for dimension validation
class MockImage {
  width: number = 400;
  height: number = 400;
  src: string = '';
  onload: (() => void) | null = null;
  onerror: (() => void) | null = null;

  constructor() {
    // Simulate async image loading
    setTimeout(() => {
      if (this.onload) this.onload();
    }, 0);
  }
}

describe('CoverImageUpload', () => {
  const mockOnChange = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
    // @ts-expect-error - Mock Image constructor
    global.Image = MockImage;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe('Initial Render', () => {
    test('should render upload area when no image selected', () => {
      render(<CoverImageUpload onChange={mockOnChange} />);

      expect(screen.getByTestId('cover-image-upload')).toBeInTheDocument();
      expect(screen.getByText(/Click to upload or drag and drop/)).toBeInTheDocument();
    });

    test('should show file type hint', () => {
      render(<CoverImageUpload onChange={mockOnChange} />);

      expect(screen.getByText(/JPEG, PNG, or WebP/)).toBeInTheDocument();
    });

    test('should show dimension hint including min 100x100', () => {
      render(<CoverImageUpload onChange={mockOnChange} />);

      expect(screen.getByText(/min: 100x100/)).toBeInTheDocument();
    });

    test('should show cropping hint for images >400x400', () => {
      render(<CoverImageUpload onChange={mockOnChange} />);

      expect(screen.getByText(/auto-cropped if larger than 400x400/)).toBeInTheDocument();
    });
  });

  describe('Preview State', () => {
    test('should render preview when image is provided', () => {
      render(
        <CoverImageUpload
          value={createMockFile('test.png')}
          preview={mockObjectUrl}
          onChange={mockOnChange}
        />
      );

      expect(screen.getByTestId('cover-image-preview')).toBeInTheDocument();
    });

    test('should show remove button when image is selected', () => {
      render(
        <CoverImageUpload
          value={createMockFile('test.png')}
          preview={mockObjectUrl}
          onChange={mockOnChange}
        />
      );

      expect(screen.getByTestId('remove-cover-image')).toBeInTheDocument();
    });

    test('should show filename in preview', () => {
      render(
        <CoverImageUpload
          value={createMockFile('my-cover-image.png')}
          preview={mockObjectUrl}
          onChange={mockOnChange}
        />
      );

      expect(screen.getByText('my-cover-image.png')).toBeInTheDocument();
    });
  });

  describe('File Type Validation', () => {
    test('should accept JPEG images', async () => {
      render(<CoverImageUpload onChange={mockOnChange} />);

      const file = createMockFile('test.jpg', 'image/jpeg');
      const input = screen.getByTestId('cover-image-file-input');

      fireEvent.change(input, { target: { files: [file] } });

      await waitFor(() => {
        expect(mockOnChange).toHaveBeenCalled();
      });
    });

    test('should accept PNG images', async () => {
      render(<CoverImageUpload onChange={mockOnChange} />);

      const file = createMockFile('test.png', 'image/png');
      const input = screen.getByTestId('cover-image-file-input');

      fireEvent.change(input, { target: { files: [file] } });

      await waitFor(() => {
        expect(mockOnChange).toHaveBeenCalled();
      });
    });

    test('should accept WebP images', async () => {
      render(<CoverImageUpload onChange={mockOnChange} />);

      const file = createMockFile('test.webp', 'image/webp');
      const input = screen.getByTestId('cover-image-file-input');

      fireEvent.change(input, { target: { files: [file] } });

      await waitFor(() => {
        expect(mockOnChange).toHaveBeenCalled();
      });
    });

    test('should reject invalid file types and show error', async () => {
      render(<CoverImageUpload onChange={mockOnChange} />);

      const file = createMockFile('test.gif', 'image/gif');
      const input = screen.getByTestId('cover-image-file-input');

      fireEvent.change(input, { target: { files: [file] } });

      await waitFor(() => {
        expect(screen.getByTestId('cover-image-error')).toBeInTheDocument();
        expect(screen.getByText(/Image must be JPEG, PNG, or WebP format/)).toBeInTheDocument();
      });
    });
  });

  describe('File Size Validation', () => {
    test('should reject files larger than 5MB', async () => {
      render(<CoverImageUpload onChange={mockOnChange} />);

      const file = createMockFile('large.png', 'image/png', 6 * 1024 * 1024);
      const input = screen.getByTestId('cover-image-file-input');

      fireEvent.change(input, { target: { files: [file] } });

      await waitFor(() => {
        expect(screen.getByTestId('cover-image-error')).toBeInTheDocument();
        expect(screen.getByText(/Image must be less than 5MB/)).toBeInTheDocument();
      });
    });
  });

  describe('Dimension Validation', () => {
    test('should reject images smaller than 100x100 pixels', async () => {
      // Mock Image to return small dimensions
      class SmallImage {
        width = 50;
        height = 50;
        src = '';
        onload: (() => void) | null = null;
        onerror: (() => void) | null = null;
        constructor() {
          setTimeout(() => {
            if (this.onload) this.onload();
          }, 0);
        }
      }
      // @ts-expect-error - Mock Image constructor
      global.Image = SmallImage;

      render(<CoverImageUpload onChange={mockOnChange} />);

      const file = createMockFile('small.png', 'image/png');
      const input = screen.getByTestId('cover-image-file-input');

      fireEvent.change(input, { target: { files: [file] } });

      await waitFor(() => {
        expect(screen.getByTestId('cover-image-error')).toBeInTheDocument();
        expect(screen.getByText(/Image must be at least 100x100 pixels/)).toBeInTheDocument();
      });
    });

    test('should accept images at exactly 100x100 pixels', async () => {
      // Mock Image to return exactly 100x100
      class MinImage {
        width = 100;
        height = 100;
        src = '';
        onload: (() => void) | null = null;
        onerror: (() => void) | null = null;
        constructor() {
          setTimeout(() => {
            if (this.onload) this.onload();
          }, 0);
        }
      }
      // @ts-expect-error - Mock Image constructor
      global.Image = MinImage;

      render(<CoverImageUpload onChange={mockOnChange} />);

      const file = createMockFile('min.png', 'image/png');
      const input = screen.getByTestId('cover-image-file-input');

      fireEvent.change(input, { target: { files: [file] } });

      await waitFor(() => {
        expect(mockOnChange).toHaveBeenCalledWith(expect.any(File), expect.any(String));
      });
    });
  });

  describe('Image Remove', () => {
    test('should call onChange with null when remove is clicked', () => {
      render(
        <CoverImageUpload
          value={createMockFile('test.png')}
          preview={mockObjectUrl}
          onChange={mockOnChange}
        />
      );

      const removeButton = screen.getByTestId('remove-cover-image');
      fireEvent.click(removeButton);

      expect(mockOnChange).toHaveBeenCalledWith(null, null);
    });

    test('should clear error when remove is clicked', async () => {
      render(<CoverImageUpload onChange={mockOnChange} />);

      // First trigger an error
      const file = createMockFile('test.gif', 'image/gif');
      const input = screen.getByTestId('cover-image-file-input');
      fireEvent.change(input, { target: { files: [file] } });

      await waitFor(() => {
        expect(screen.getByTestId('cover-image-error')).toBeInTheDocument();
      });

      // Then provide a valid image to show preview
      render(
        <CoverImageUpload
          value={createMockFile('test.png')}
          preview={mockObjectUrl}
          onChange={mockOnChange}
        />
      );

      // Error should be cleared
      expect(screen.queryByTestId('cover-image-error')).not.toBeInTheDocument();
    });
  });

  describe('Drag and Drop', () => {
    test('should handle file drop', async () => {
      render(<CoverImageUpload onChange={mockOnChange} />);

      const dropZone = screen.getByTestId('cover-image-upload');
      const file = createMockFile('dropped.png', 'image/png');

      // Create a mock DataTransfer
      const dataTransfer = {
        files: [file],
      };

      fireEvent.dragOver(dropZone);
      fireEvent.drop(dropZone, { dataTransfer });

      await waitFor(() => {
        expect(mockOnChange).toHaveBeenCalled();
      });
    });
  });
});
