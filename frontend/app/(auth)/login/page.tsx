import { LoginForm } from '@/components/auth/LoginForm';

export default function LoginPage() {
  return (
    <div className="space-y-6">
      <div className="text-center">
        <h1 className="text-3xl font-bold">Log In</h1>
        <p className="mt-2 text-sm text-gray-600 dark:text-gray-400">
          Welcome back to PodForger
        </p>
      </div>

      <LoginForm />
    </div>
  );
}
