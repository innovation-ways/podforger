'use client';

import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { useResetPassword } from '@/lib/hooks/useAuth';
import { resetPasswordSchema } from '@/lib/utils/validation';
import type { z } from 'zod';

type ResetPasswordFormData = z.infer<typeof resetPasswordSchema>;

export function ResetPasswordForm() {
  const [submitted, setSubmitted] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ResetPasswordFormData>({
    resolver: zodResolver(resetPasswordSchema),
  });

  const resetMutation = useResetPassword();

  const onSubmit = async (data: ResetPasswordFormData) => {
    await resetMutation.mutateAsync(data);
    setSubmitted(true);
  };

  if (submitted) {
    return (
      <div className="text-center space-y-4" data-testid="success-message">
        <p className="text-green-600">
          Password reset email sent! Check your inbox.
        </p>
        <Button variant="outline" onClick={() => setSubmitted(false)}>
          Send another email
        </Button>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <div>
        <Label htmlFor="email">Email</Label>
        <Input
          id="email"
          type="email"
          data-testid="email-input"
          {...register('email')}
        />
        {errors.email && (
          <p className="text-sm text-red-500 mt-1">{errors.email.message}</p>
        )}
      </div>

      <Button
        type="submit"
        className="w-full"
        data-testid="reset-button"
        disabled={resetMutation.isPending}
      >
        {resetMutation.isPending ? 'Sending...' : 'Send Reset Link'}
      </Button>
    </form>
  );
}
