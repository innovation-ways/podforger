'use client';

import React, { createContext, useContext, useEffect, useState } from 'react';
import { useUserPreferences, useUpdateUserPreferences } from '@/lib/hooks/useUserProfile';
import type { ThemeType } from '@/lib/api/types';

interface ThemeContextType {
  theme: ThemeType;
  effectiveTheme: 'light' | 'dark'; // Actual applied theme
  setTheme: (theme: ThemeType) => void;
  isLoading: boolean;
}

const ThemeContext = createContext<ThemeContextType | undefined>(undefined);

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const { data: preferences, isLoading } = useUserPreferences();
  const updatePreferences = useUpdateUserPreferences();

  const [effectiveTheme, setEffectiveTheme] = useState<'light' | 'dark'>('light');

  const theme = preferences?.theme || 'system';

  // Determine effective theme based on user preference and system preference
  useEffect(() => {
    const determineTheme = () => {
      if (theme === 'system') {
        // Check system preference
        const isDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        return isDark ? 'dark' : 'light';
      }
      return theme;
    };

    const newEffectiveTheme = determineTheme();
    setEffectiveTheme(newEffectiveTheme);

    // Apply theme to document
    if (newEffectiveTheme === 'dark') {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }

    // Listen for system theme changes when theme is 'system'
    if (theme === 'system') {
      const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
      const handleChange = (e: MediaQueryListEvent) => {
        const newTheme = e.matches ? 'dark' : 'light';
        setEffectiveTheme(newTheme);
        if (newTheme === 'dark') {
          document.documentElement.classList.add('dark');
        } else {
          document.documentElement.classList.remove('dark');
        }
      };

      mediaQuery.addEventListener('change', handleChange);
      return () => mediaQuery.removeEventListener('change', handleChange);
    }
  }, [theme]);

  const setTheme = (newTheme: ThemeType) => {
    updatePreferences.mutate({ theme: newTheme });
  };

  return (
    <ThemeContext.Provider value={{ theme, effectiveTheme, setTheme, isLoading }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  const context = useContext(ThemeContext);
  if (context === undefined) {
    throw new Error('useTheme must be used within a ThemeProvider');
  }
  return context;
}
