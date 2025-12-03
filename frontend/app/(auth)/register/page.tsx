import { RegisterForm } from '@/components/auth/RegisterForm';
import Link from 'next/link';

export default function RegisterPage() {
  return (
    <div className="space-y-6">
      <div className="text-center">
        <h1 className="text-3xl font-bold">Sign Up</h1>
        <p className="mt-2 text-sm text-gray-600 dark:text-gray-400">
          Create your PodForger account
        </p>
      </div>

      <RegisterForm />

      <div className="text-center text-sm">
        Already have an account?{' '}
        <Link href="/auth/signin" className="text-primary hover:underline">
          Log in
        </Link>
      </div>
    </div>
  );
}
