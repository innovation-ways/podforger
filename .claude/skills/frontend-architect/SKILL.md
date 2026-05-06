---
name: frontend-architecture
description: Design frontend architectures with component hierarchies, state management, and accessibility standards. Use when asked to architect frontend systems, design component structures, plan state management, or ensure accessibility compliance (e.g., "design the frontend architecture for X", "how should we structure the components?", "plan state management for Y").
---

# Frontend Architecture

Design scalable, accessible frontend systems with clear component hierarchies and effective state management.

## Architecture Principles

### Component Design
- Single responsibility components
- Composition over inheritance
- Props down, events up
- Presentational vs container separation

### State Management
- Minimal global state
- Co-locate state with usage
- Derive computed values
- Immutable updates

## Component Hierarchy

```
Page (Route level)
├── Layout (Structure)
│   ├── Header (Navigation)
│   ├── Sidebar (Context navigation)
│   └── Main Content
│       ├── Feature Container (Data fetching, state)
│       │   ├── Feature Component (Logic)
│       │   │   ├── UI Component (Presentation)
│       │   │   └── UI Component
│       │   └── Feature Component
│       └── Feature Container
└── Footer
```

### Component Types

| Type | Responsibility | State | Example |
|------|---------------|-------|---------|
| Page | Route entry, layout | Minimal | `EpisodesPage` |
| Container | Data fetching, orchestration | Yes | `EpisodeListContainer` |
| Feature | Business logic | Local | `EpisodeCard` |
| UI | Presentation only | None | `Button`, `Card` |

## State Management Strategy

### State Placement

| State Type | Location | Example |
|------------|----------|---------|
| Server state | TanStack Query | API responses |
| Global UI | Context/Zustand | Theme, auth |
| Local UI | useState | Form inputs |
| URL state | Router | Filters, pagination |
| Form state | React Hook Form | Form data |

### Data Fetching Pattern

```typescript
// TanStack Query pattern
const { data, isLoading, error } = useQuery({
  queryKey: ['episodes', podcastId],
  queryFn: () => fetchEpisodes(podcastId),
  staleTime: 5 * 60 * 1000, // 5 minutes
});

// Mutations with optimistic updates
const mutation = useMutation({
  mutationFn: createEpisode,
  onMutate: async (newEpisode) => {
    // Optimistic update
  },
  onSettled: () => {
    queryClient.invalidateQueries(['episodes']);
  },
});
```

## Accessibility Standards

### WCAG 2.1 AA Requirements

| Requirement | Implementation |
|-------------|----------------|
| Keyboard navigation | All interactive elements focusable |
| Screen reader | Semantic HTML, ARIA labels |
| Color contrast | 4.5:1 for normal text |
| Focus indicators | Visible focus rings |
| Alt text | All images have descriptions |

### Accessibility Checklist

- [ ] Semantic HTML elements (`<nav>`, `<main>`, `<article>`)
- [ ] Heading hierarchy (h1 → h2 → h3)
- [ ] Form labels associated with inputs
- [ ] Error messages linked to fields
- [ ] Skip navigation link
- [ ] Focus management for modals
- [ ] ARIA live regions for dynamic content

## Performance Patterns

### Code Splitting
```typescript
// Route-based splitting
const EpisodePage = lazy(() => import('./pages/EpisodePage'));

// Component-based splitting
const HeavyChart = lazy(() => import('./components/HeavyChart'));
```

### Rendering Optimization
- `React.memo` for expensive components
- `useMemo` for expensive computations
- `useCallback` for callback stability
- Virtual lists for long lists

## Output Format

```markdown
## Frontend Architecture: [Feature Name]

### Component Structure
```
pages/episodes/
├── page.tsx (EpisodesPage)
├── components/
│   ├── EpisodeList.tsx (Container)
│   ├── EpisodeCard.tsx (Feature)
│   ├── EpisodeFilters.tsx (Feature)
│   └── EpisodePlayer.tsx (Feature)
└── hooks/
    ├── useEpisodes.ts
    └── useEpisodePlayer.ts
```

### State Management
| State | Type | Location |
|-------|------|----------|
| Episodes list | Server | TanStack Query |
| Selected episode | Local | useState |
| Player state | Global | Context |
| Filters | URL | useSearchParams |

### Data Flow
1. Page mounts → useEpisodes fetches
2. User selects → local state updates
3. Play clicked → context updates
4. Filter change → URL updates → refetch

### Accessibility Considerations
- Episode cards: button role, keyboard accessible
- Player: media controls, captions support
- Filters: labeled inputs, clear announcements
```

## Anti-Patterns

- **Don't prop drill deeply**: Use context or composition
- **Don't fetch in render**: Use effects or suspense
- **Don't mutate state**: Always return new objects
- **Don't ignore accessibility**: It's not optional
