'use client';

import { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Home, Mic, Plus, Library, Settings, ChevronLeft, ChevronRight } from 'lucide-react';
import { toast } from 'sonner';
import { cn } from '@/lib/utils';

interface SidebarProps {
  className?: string;
}

interface NavItem {
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  disabled?: boolean;
  onClick?: (e: React.MouseEvent) => void;
}

const NAV_ITEMS: NavItem[] = [
  {
    href: '/dashboard',
    icon: Home,
    label: 'Home',
  },
  {
    href: '/dashboard/podcasts',
    icon: Mic,
    label: 'My Podcasts',
  },
  {
    href: '/dashboard/podcasts/new',
    icon: Plus,
    label: 'Create Podcast',
  },
  {
    href: '#',
    icon: Library,
    label: 'Library',
    disabled: true,
    onClick: (e) => {
      e.preventDefault();
      toast.info('Podcast Library coming soon!');
    },
  },
  {
    href: '/dashboard/settings',
    icon: Settings,
    label: 'Settings',
  },
];

export function Sidebar({ className }: SidebarProps) {
  const pathname = usePathname();

  // Load collapsed state from localStorage during initialization
  const [collapsed, setCollapsed] = useState(() => {
    if (typeof window === 'undefined') return false;
    const savedState = localStorage.getItem('sidebar-collapsed');
    return savedState === 'true';
  });

  // Save collapsed state to localStorage
  const toggleCollapsed = () => {
    const newState = !collapsed;
    setCollapsed(newState);
    localStorage.setItem('sidebar-collapsed', String(newState));
  };

  return (
    <aside
      data-testid="sidebar"
      className={cn(
        'fixed left-0 top-16 bottom-0 bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 transition-all duration-300 hidden lg:block',
        collapsed ? 'w-16' : 'w-64',
        className
      )}
    >
      <div className="h-full flex flex-col relative">
        {/* Collapse/Expand Toggle Button */}
        <button
          onClick={toggleCollapsed}
          className="absolute -right-3 top-20 z-10 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-full p-1 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? (
            <ChevronRight className="w-4 h-4 text-slate-700 dark:text-white" />
          ) : (
            <ChevronLeft className="w-4 h-4 text-slate-700 dark:text-white" />
          )}
        </button>

        {/* Navigation Links */}
        <nav className="flex-1 px-3 py-6">
          <ul className="space-y-2">
            {NAV_ITEMS.map((item) => {
              const isActive =
                pathname === item.href ||
                (item.href !== '/' &&
                  item.href !== '#' &&
                  pathname.startsWith(item.href));
              const Icon = item.icon;

              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    className={cn(
                      'flex items-center gap-3 px-3 py-2 rounded-lg transition-colors',
                      isActive
                        ? 'bg-purple-600 dark:bg-purple-700 text-white'
                        : 'text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800',
                      item.disabled && 'opacity-50 cursor-not-allowed',
                      collapsed && 'justify-center'
                    )}
                    aria-current={isActive ? 'page' : undefined}
                    title={collapsed ? item.label : undefined}
                    onClick={(e) => {
                      if (item.disabled && item.onClick) {
                        item.onClick(e);
                      }
                    }}
                  >
                    <Icon className="w-5 h-5 shrink-0" />
                    {!collapsed && <span className="text-sm font-medium">{item.label}</span>}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
      </div>
    </aside>
  );
}
