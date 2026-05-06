/**
 * GenerateConfirmDialog Component for F099: Schedule Calendar View
 *
 * Confirmation dialog for generating episodes manually.
 * Uses modal pattern with backdrop for dismissal.
 */
'use client';

import { Zap } from 'lucide-react';

export interface GenerateConfirmDialogProps {
  podcastTitle: string;
  onConfirm: () => void;
  onCancel: () => void;
}

export function GenerateConfirmDialog({
  podcastTitle,
  onConfirm,
  onCancel,
}: GenerateConfirmDialogProps) {
  return (
    <div
      className="fixed inset-0 z-[60] flex items-center justify-center"
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-dialog-title"
      data-testid="generate-confirm-dialog"
    >
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/60"
        onClick={onCancel}
        data-testid="dialog-backdrop"
      />

      {/* Dialog */}
      <div
        className="
          relative z-10 w-[400px] p-6
          bg-background rounded-2xl border border-border
          shadow-2xl animate-scale-in
        "
      >
        {/* Icon */}
        <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center mb-4">
          <Zap className="w-6 h-6 text-primary" />
        </div>

        {/* Title */}
        <h4
          id="confirm-dialog-title"
          className="text-lg font-semibold text-foreground mb-2"
        >
          Generate Episode
        </h4>

        {/* Message */}
        <p className="text-sm text-muted-foreground mb-6">
          Are you sure you want to generate an episode for &ldquo;{podcastTitle}
          &rdquo; now? This will use your quota credits.
        </p>

        {/* Actions */}
        <div className="flex gap-3">
          <button
            onClick={onCancel}
            className="
              flex-1 px-4 py-2.5
              bg-secondary border border-border
              text-foreground font-medium rounded-xl
              hover:bg-secondary/80
              transition-colors
            "
            data-testid="cancel-btn"
          >
            Cancel
          </button>
          <button
            onClick={onConfirm}
            className="
              flex-1 px-4 py-2.5
              bg-primary text-primary-foreground
              font-semibold rounded-xl
              hover:bg-primary/90
              transition-colors
            "
            data-testid="confirm-btn"
          >
            Generate
          </button>
        </div>
      </div>
    </div>
  );
}

export default GenerateConfirmDialog;
