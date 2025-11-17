import { Mail, Mic } from "lucide-react";
import Link from "next/link";

export default function ContactPage() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-white to-purple-50 dark:from-gray-950 dark:to-gray-900">
      <div className="max-w-4xl mx-auto px-4 py-16">
        <div className="text-center mb-12">
          <div className="flex justify-center mb-6">
            <Mic className="w-16 h-16 text-purple-600 dark:text-purple-400" />
          </div>
          <h1 className="text-4xl font-bold mb-4">Contact Us</h1>
          <p className="text-xl text-gray-600 dark:text-gray-400">
            Coming Soon
          </p>
        </div>

        <div className="bg-white dark:bg-gray-900 rounded-lg shadow-lg p-8 border border-gray-200 dark:border-gray-800">
          <p className="text-gray-600 dark:text-gray-400 mb-6">
            This page is currently under construction. In the meantime, you can reach us at:
          </p>

          <div className="flex items-center gap-3 mb-6 p-4 bg-purple-50 dark:bg-purple-900/20 rounded-lg">
            <Mail className="w-5 h-5 text-purple-600 dark:text-purple-400" />
            <a
              href="mailto:info@innovation-ways.com"
              className="text-purple-600 dark:text-purple-400 hover:text-purple-700 dark:hover:text-purple-300"
            >
              info@innovation-ways.com
            </a>
          </div>

          <Link
            href="/"
            className="inline-flex items-center text-purple-600 dark:text-purple-400 hover:text-purple-700 dark:hover:text-purple-300"
          >
            ← Back to Home
          </Link>
        </div>
      </div>
    </div>
  );
}
