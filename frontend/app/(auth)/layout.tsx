export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50 dark:bg-gray-900">
      <main id="main-content" role="main" tabIndex={-1} className="w-full max-w-md space-y-8 px-4">
        {children}
      </main>
    </div>
  );
}
