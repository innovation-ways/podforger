---
name: react-development
description: Build React components with Next.js, implement responsive layouts, and handle client-side state. Use when asked to create React components, build UI features, implement frontend functionality, or fix frontend issues (e.g., "create a component for X", "build the UI for Y", "fix the frontend bug in Z", "implement this design").
---

# React Development

Build production-ready React components with Next.js, following modern patterns and best practices.

## Component Patterns

### Functional Component Structure

```typescript
// component.tsx
'use client'; // Only if client-side interactivity needed

import { useState, useCallback } from 'react';
import { ComponentProps } from './types';

interface Props {
  title: string;
  onAction?: (id: string) => void;
  children?: React.ReactNode;
}

export function Component({ title, onAction, children }: Props) {
  const [isOpen, setIsOpen] = useState(false);

  const handleAction = useCallback((id: string) => {
    onAction?.(id);
  }, [onAction]);

  return (
    <div className="...">
      <h2>{title}</h2>
      {children}
    </div>
  );
}
```

### Custom Hook Pattern

```typescript
// useFeature.ts
export function useFeature(id: string) {
  const [data, setData] = useState<Data | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    fetchData(id)
      .then(setData)
      .catch(setError)
      .finally(() => setIsLoading(false));
  }, [id]);

  return { data, isLoading, error };
}
```

## Next.js Patterns

### Server vs Client Components

| Use Server Component | Use Client Component |
|---------------------|---------------------|
| Data fetching | Event handlers |
| Static content | useState/useEffect |
| Backend access | Browser APIs |
| Sensitive operations | Interactive UI |

### App Router Structure

```
app/
├── layout.tsx          # Root layout
├── page.tsx            # Home page
├── (dashboard)/        # Route group
│   ├── layout.tsx      # Dashboard layout
│   └── episodes/
│       ├── page.tsx    # Episodes list
│       └── [id]/
│           └── page.tsx # Episode detail
└── api/
    └── v1/
        └── [...path]/
            └── route.ts # API proxy
```

## State Management

### Local State (useState)
```typescript
const [count, setCount] = useState(0);
const [user, setUser] = useState<User | null>(null);
```

### Server State (TanStack Query)
```typescript
const { data, isLoading } = useQuery({
  queryKey: ['episodes', podcastId],
  queryFn: () => api.getEpisodes(podcastId),
});

const mutation = useMutation({
  mutationFn: api.createEpisode,
  onSuccess: () => {
    queryClient.invalidateQueries(['episodes']);
  },
});
```

### Form State (React Hook Form)
```typescript
const { register, handleSubmit, formState: { errors } } = useForm<FormData>();

const onSubmit = (data: FormData) => {
  mutation.mutate(data);
};
```

## Styling with Tailwind

### Responsive Design
```tsx
<div className="
  w-full              // Mobile first
  md:w-1/2            // Tablet
  lg:w-1/3            // Desktop
  p-4 md:p-6 lg:p-8   // Responsive padding
">
```

### Common Patterns
```tsx
// Card
<div className="bg-white rounded-lg shadow-md p-6">

// Button
<button className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors">

// Input
<input className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500">

// Flex container
<div className="flex items-center justify-between gap-4">
```

## Error Handling

```typescript
// Error boundary (class component still needed)
class ErrorBoundary extends React.Component {
  state = { hasError: false };

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return <ErrorFallback />;
    }
    return this.props.children;
  }
}

// API error handling
try {
  const data = await api.fetch();
} catch (error) {
  if (error instanceof ApiError) {
    toast.error(error.message);
  } else {
    toast.error('An unexpected error occurred');
  }
}
```

## Testing Approach

```typescript
// Component test
import { render, screen, fireEvent } from '@testing-library/react';

test('renders and handles click', () => {
  const handleClick = jest.fn();
  render(<Button onClick={handleClick}>Click me</Button>);

  fireEvent.click(screen.getByText('Click me'));

  expect(handleClick).toHaveBeenCalledTimes(1);
});
```

## Output Requirements

1. **Working code**: Components must be functional, not stubs
2. **Type safety**: Full TypeScript with proper interfaces
3. **Accessibility**: Keyboard navigation, ARIA attributes
4. **Responsive**: Mobile-first design
5. **Error handling**: Graceful error states

## Anti-Patterns

- **Don't use `any`**: Define proper types
- **Don't forget loading states**: Always handle async UI
- **Don't ignore errors**: Show user-friendly messages
- **Don't inline everything**: Extract reusable components
- **Don't forget keys**: Always key list items properly
