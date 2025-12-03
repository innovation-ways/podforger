import { ResetPasswordForm } from '@/components/auth/ResetPasswordForm';
import Link from 'next/link';

export default function ResetPasswordPage() {
  return (
    <div className="space-y-6">
      <div className="text-center">
        <h1 className="text-3xl font-bold">Reset Password</h1>
        <p className="mt-2 text-sm text-gray-600 dark:text-gray-400">
          Enter your email to receive a reset link
        </p>
      </div>

      <ResetPasswordForm />

      <div className="text-center text-sm">
        Remember your password?{' '}
        <Link href="/auth/signin" className="text-primary hover:underline">
          Log in
        </Link>
      </div>
    </div>
  );
}
