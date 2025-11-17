# F058: Enhanced Podcast View - Frontend Design

**Feature ID**: F058-Frontend
**Feature Name**: Enhanced Podcast View - Frontend Implementation
**Status**: Design Phase
**Priority**: High
**Created**: 2025-11-11
**Last Updated**: 2025-11-11
**Design Version**: 1.0
**References**: F058-Overview-Enhanced-Podcast-View.md, F058-Backend-Enhanced-Podcast-View.md

---

## Table of Contents

1. [Overview](#overview)
2. [Prerequisites](#prerequisites)
3. [Technology Stack](#technology-stack)
4. [Page Structure & Routing](#page-structure--routing)
5. [Component Specifications](#component-specifications)
6. [Responsive Design Implementation](#responsive-design-implementation)
7. [State Management](#state-management)
8. [API Integration](#api-integration)
9. [TDD Requirements](#tdd-requirements)
10. [Accessibility Implementation](#accessibility-implementation)
11. [Performance Optimization](#performance-optimization)

---

## Overview

### Purpose

Implement the frontend UI for the Enhanced Podcast View feature (F058), providing users with a Spotify-inspired master-detail interface for managing podcasts and episodes.

### Scope

**In Scope**:
✅ Next.js 15 App Router page structure with nested routes
✅ Responsive three-zone layout (mobile → tablet → desktop)
✅ URL-based state management with browser navigation
✅ React components for all UI elements
✅ Interactive timeline with segment hover-to-play
✅ Voice sample inline player with fallback logic
✅ Cover image upload with drag-and-drop + crop tool
✅ Content area chip selector (visual, max 5)
✅ Schedule selector with dynamic fields
✅ Caster cards with voice sample buttons
✅ Episode detail drawer with slide-in animation
✅ Audio player for full episodes and segments
✅ Share dialog with social media integration
✅ Unit tests (Vitest) + E2E tests (Playwright)
✅ Accessibility compliance (WCAG 2.1 AA)

**Out of Scope**:
❌ Backend implementation (see F058-Backend design doc)
❌ Real-time updates (WebSocket push notifications)
❌ Episode regeneration UI (existing feature)

---

## Prerequisites

### Required Reading

1. **F058-Overview-Enhanced-Podcast-View.md** - Functional spec and UX patterns
2. **F058-Backend-Enhanced-Podcast-View.md** - API contracts and endpoints
3. **docs/frontend-architecture.md** - Frontend architecture patterns
4. **CLAUDE.md** - PodForger coding guidelines

### Existing Frontend Patterns

This feature builds on existing patterns:
- Next.js 15 App Router (already in use)
- Tailwind CSS for styling
- Shadcn/UI components (existing component library)
- React Hook Form for form validation
- Tanstack Query (React Query) for API state management
- Zustand for client-side global state (optional)

---

## Technology Stack

### Core Framework
- **Next.js**: 15.x (App Router)
- **React**: 19.x
- **TypeScript**: 5.x

### Styling
- **Tailwind CSS**: 3.x
- **Shadcn/UI**: Component library
- **Framer Motion**: Animations (slide-in drawer, transitions)
- **Lucide React**: Modern icon set

### State & Data Fetching
- **Tanstack Query** (React Query): Server state management
- **Zustand**: Client state (audio player, UI toggles)
- **React Hook Form**: Form validation
- **Zod**: Schema validation

### Media Handling
- **react-image-crop**: Cover image cropping
- **Wavesurfer.js**: Audio waveform visualization (timeline)
- **React Player** or HTML5 Audio: Audio playback

### Testing
- **Vitest**: Unit testing
- **Testing Library**: Component testing
- **Playwright**: E2E testing
- **Axe-core**: Accessibility testing

---

## Page Structure & Routing

### Next.js App Router Structure

```
app/
  (dashboard)/
    layout.tsx                          # Dashboard layout wrapper
    podcasts/
      page.tsx                          # PodcastsIndexPage (list view)
      [podcastId]/
        page.tsx                        # PodcastDetailPage (detail + episodes)
        layout.tsx                      # Optional: Podcast-level layout
        [episodeId]/
          page.tsx                      # EpisodeDetailPage (drawer trigger)
```

### Route Patterns

| URL | Component | Description |
|-----|-----------|-------------|
| `/dashboard/podcasts` | `PodcastsIndexPage` | List view with left sidebar (no selection) |
| `/dashboard/podcasts/123` | `PodcastDetailPage` | Podcast detail + episodes list |
| `/dashboard/podcasts/123/456` | `EpisodeDetailPage` | Episode drawer open |

### URL State Management

**Next.js 15 useRouter and useParams**:

```typescript
// app/(dashboard)/podcasts/[podcastId]/page.tsx
import { useParams, useRouter } from 'next/navigation';

export default function PodcastDetailPage() {
  const params = useParams();
  const router = useRouter();

  const podcastId = parseInt(params.podcastId as string);

  // Navigate to episode
  const handleEpisodeClick = (episodeId: number) => {
    router.push(`/dashboard/podcasts/${podcastId}/${episodeId}`);
  };

  // Navigate back
  const handleBackClick = () => {
    router.push('/dashboard/podcasts');
  };

  return <PodcastDetailView podcastId={podcastId} />;
}
```

---

## Component Specifications

### Top-Level Components

#### 1. PodcastsIndexPage

**File**: `app/(dashboard)/podcasts/page.tsx`

**Purpose**: Container page for podcast list view

**Props**: None (uses router for state)

**State**:
- Selected podcast ID (from URL params)
- Filter toggle (All / Active / Archived)

**Rendering**:

```tsx
<div className="flex h-screen">
  <PodcastListSidebar
    filter={filter}
    onFilterChange={setFilter}
    selectedPodcastId={null}
  />
  <div className="flex-1 flex items-center justify-center">
    <EmptyState message="Select a podcast to view details" />
  </div>
</div>
```

---

#### 2. PodcastDetailPage

**File**: `app/(dashboard)/podcasts/[podcastId]/page.tsx`

**Purpose**: Container page for podcast detail + episodes list

**Props**: None (uses router for state)

**Data Fetching**:

```typescript
const { data: podcast, isLoading } = useQuery({
  queryKey: ['podcast', podcastId],
  queryFn: () => api.podcasts.getEnhancedDetail(podcastId),
  enabled: !!podcastId,
});
```

**Rendering**:

```tsx
<div className="flex h-screen">
  <PodcastListSidebar
    filter="active"
    selectedPodcastId={podcastId}
  />
  <PodcastDetailPanel podcast={podcast} />
</div>
```

---

#### 3. EpisodeDetailPage

**File**: `app/(dashboard)/podcasts/[podcastId]/[episodeId]/page.tsx`

**Purpose**: Trigger episode drawer to open (drawer rendered by PodcastDetailPage)

**Implementation Strategy**:

**Option A: Parallel Route (recommended)**

```
app/(dashboard)/podcasts/[podcastId]/
  @drawer/
    [episodeId]/
      page.tsx    # Episode drawer content
  layout.tsx      # Renders drawer slot
  page.tsx        # Podcast detail
```

**Option B: Intercepting Route**

```
app/(dashboard)/podcasts/[podcastId]/
  (...)episodes/
    [episodeId]/
      page.tsx    # Intercepts navigation, shows drawer
```

**Option C: Client-Side Modal (simpler)**

```typescript
// app/(dashboard)/podcasts/[podcastId]/page.tsx
const params = useParams();
const episodeId = params.episodeId ? parseInt(params.episodeId as string) : null;

return (
  <>
    <PodcastDetailPanel podcast={podcast} />
    {episodeId && (
      <EpisodeDetailDrawer
        episodeId={episodeId}
        onClose={() => router.push(`/dashboard/podcasts/${podcastId}`)}
      />
    )}
  </>
);
```

**Recommendation**: Use **Option C** (client-side modal) for simplicity and better animation control.

---

### PodcastListSidebar Component

**File**: `components/podcasts/PodcastListSidebar.tsx`

**Props**:

```typescript
interface PodcastListSidebarProps {
  filter: 'all' | 'active' | 'archived';
  onFilterChange: (filter: 'all' | 'active' | 'archived') => void;
  selectedPodcastId: number | null;
}
```

**Data Fetching**:

```typescript
const { data: podcasts } = useQuery({
  queryKey: ['podcasts', filter],
  queryFn: () => api.podcasts.list({ filter }),
});
```

**Rendering**:

```tsx
<aside className="w-[300px] border-r bg-gray-50 overflow-y-auto">
  {/* Filter Tabs */}
  <div className="flex gap-2 p-4 border-b">
    <FilterTab active={filter === 'all'} onClick={() => onFilterChange('all')}>
      All
    </FilterTab>
    <FilterTab active={filter === 'active'} onClick={() => onFilterChange('active')}>
      Active
    </FilterTab>
    <FilterTab active={filter === 'archived'} onClick={() => onFilterChange('archived')}>
      Archived
    </FilterTab>
  </div>

  {/* Podcast List */}
  <div className="space-y-2 p-4">
    {podcasts?.map((podcast) => (
      <PodcastListItem
        key={podcast.podcast_id}
        podcast={podcast}
        isSelected={podcast.podcast_id === selectedPodcastId}
      />
    ))}
  </div>
</aside>
```

**Responsive Behavior**:
- Desktop (>1024px): Fixed width 300px
- Tablet (768-1024px): Fixed width 250px
- Mobile (<768px): Full screen view, hide when podcast selected

---

### PodcastListItem Component

**File**: `components/podcasts/PodcastListItem.tsx`

**Props**:

```typescript
interface PodcastListItemProps {
  podcast: {
    podcast_id: number;
    title: string;
    cover_image_url: string;
    episode_stats: { total: number; last_generated_date: string };
  };
  isSelected: boolean;
}
```

**Rendering**:

```tsx
<Link
  href={`/dashboard/podcasts/${podcast.podcast_id}`}
  className={cn(
    'flex gap-3 p-3 rounded-lg hover:bg-gray-100 transition-colors',
    isSelected && 'bg-primary-50 border-2 border-primary-500'
  )}
>
  {/* Thumbnail */}
  <img
    src={podcast.cover_image_url}
    alt={podcast.title}
    className="w-12 h-12 rounded-md object-cover"
  />

  {/* Metadata */}
  <div className="flex-1 min-w-0">
    <h3 className="font-semibold text-sm truncate">{podcast.title}</h3>
    <p className="text-xs text-gray-500">
      {podcast.episode_stats.total} episodes
    </p>
    {podcast.episode_stats.last_generated_date && (
      <p className="text-xs text-gray-400">
        Last: {formatDate(podcast.episode_stats.last_generated_date)}
      </p>
    )}
  </div>
</Link>
```

---

### PodcastDetailPanel Component

**File**: `components/podcasts/PodcastDetailPanel.tsx`

**Props**:

```typescript
interface PodcastDetailPanelProps {
  podcast: PodcastDetailResponse;
}
```

**State**:

```typescript
const [isEditMode, setIsEditMode] = useState(false);
```

**Rendering**:

```tsx
<main className="flex-1 overflow-y-auto">
  {/* Podcast Header */}
  <PodcastHeader
    podcast={podcast}
    isEditMode={isEditMode}
    onToggleEdit={() => setIsEditMode(!isEditMode)}
  />

  {/* Edit Form (conditional) */}
  {isEditMode && (
    <PodcastEditForm
      podcast={podcast}
      onSave={handleSave}
      onCancel={() => setIsEditMode(false)}
    />
  )}

  {/* Episodes List */}
  <EpisodesList podcastId={podcast.podcast_id} />
</main>
```

---

### PodcastHeader Component

**File**: `components/podcasts/PodcastHeader.tsx`

**Props**:

```typescript
interface PodcastHeaderProps {
  podcast: PodcastDetailResponse;
  isEditMode: boolean;
  onToggleEdit: () => void;
}
```

**Rendering**:

```tsx
<header className="p-6 border-b">
  <div className="flex gap-6">
    {/* Cover Image */}
    <img
      src={podcast.cover_image_url}
      alt={podcast.title}
      className="w-32 h-32 rounded-lg shadow-md"
    />

    {/* Metadata */}
    <div className="flex-1">
      {isEditMode ? (
        <Input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          className="text-3xl font-bold"
        />
      ) : (
        <h1 className="text-3xl font-bold">{podcast.title}</h1>
      )}

      {isEditMode ? (
        <Textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          className="mt-2"
        />
      ) : (
        <p className="mt-2 text-gray-600">{podcast.description}</p>
      )}

      {/* Action Buttons */}
      <div className="mt-4 flex gap-2">
        {isEditMode ? (
          <>
            <Button onClick={handleSave}>Save</Button>
            <Button variant="outline" onClick={onToggleEdit}>Cancel</Button>
          </>
        ) : (
          <Button onClick={onToggleEdit}>Edit</Button>
        )}
      </div>
    </div>
  </div>
</header>
```

---

### PodcastEditForm Component

**File**: `components/podcasts/PodcastEditForm.tsx`

**Form Management**: Use React Hook Form + Zod validation

```typescript
const formSchema = z.object({
  title: z.string().min(3).max(200),
  description: z.string().max(2000).optional(),
  schedule: z.object({
    frequency: z.enum(['daily', 'weekly', 'monthly', 'manual']),
    day_of_week: z.number().min(0).max(6).nullable(),
    time_of_day: z.string().regex(/^([01]\d|2[0-3]):[0-5]\d$/),
  }),
  caster_ids: z.array(z.number()).min(1),
  content_area_ids: z.array(z.number()).min(1).max(5),
});

const form = useForm({
  resolver: zodResolver(formSchema),
  defaultValues: {
    title: podcast.title,
    description: podcast.description,
    schedule: podcast.schedule,
    caster_ids: podcast.casters.map((c) => c.caster_id),
    content_area_ids: podcast.content_areas.map((ca) => ca.content_area_id),
  },
});
```

**Rendering**:

```tsx
<form onSubmit={form.handleSubmit(onSubmit)} className="p-6 space-y-6">
  {/* Cover Image Upload */}
  <CoverImageUpload
    currentImageUrl={podcast.cover_image_url}
    onUpload={handleCoverUpload}
  />

  {/* Schedule Selector */}
  <ScheduleSelector control={form.control} />

  {/* Content Area Chip Selector */}
  <ContentAreaChipSelector
    control={form.control}
    maxAreas={5}
  />

  {/* Caster Cards */}
  <CasterCardList control={form.control} />

  {/* Action Buttons */}
  <div className="flex gap-2">
    <Button type="submit">Save Changes</Button>
    <Button type="button" variant="outline" onClick={onCancel}>
      Cancel
    </Button>
  </div>
</form>
```

---

### CoverImageUpload Component

**File**: `components/podcasts/CoverImageUpload.tsx`

**State**:

```typescript
const [isDragging, setIsDragging] = useState(false);
const [selectedFile, setSelectedFile] = useState<File | null>(null);
const [showCropModal, setShowCropModal] = useState(false);
const [croppedImage, setCroppedImage] = useState<string | null>(null);
```

**Drag and Drop**:

```typescript
const handleDrop = (e: React.DragEvent) => {
  e.preventDefault();
  setIsDragging(false);

  const file = e.dataTransfer.files[0];
  if (file && file.type.startsWith('image/')) {
    setSelectedFile(file);
    setShowCropModal(true);
  }
};
```

**File Browser**:

```tsx
<input
  ref={fileInputRef}
  type="file"
  accept="image/jpeg,image/png,image/webp"
  className="hidden"
  onChange={handleFileSelect}
/>
<Button onClick={() => fileInputRef.current?.click()}>
  Browse Files
</Button>
```

**Crop Modal**:

```tsx
{showCropModal && (
  <Dialog open onClose={() => setShowCropModal(false)}>
    <ImageCropTool
      image={selectedFile}
      aspect={1} // Square
      onCropComplete={handleCropComplete}
      onCancel={() => setShowCropModal(false)}
    />
  </Dialog>
)}
```

**Library**: Use `react-image-crop` or `react-easy-crop` for cropping

---

### ScheduleSelector Component

**File**: `components/podcasts/ScheduleSelector.tsx`

**Dynamic Fields Based on Frequency**:

```tsx
<div className="space-y-4">
  {/* Frequency Dropdown */}
  <Select
    value={frequency}
    onValueChange={(value) => {
      setFrequency(value);
      if (value === 'manual') {
        setTimeOfDay(null);
        setDayOfWeek(null);
      }
    }}
  >
    <SelectItem value="daily">Daily</SelectItem>
    <SelectItem value="weekly">Weekly</SelectItem>
    <SelectItem value="monthly">Monthly</SelectItem>
    <SelectItem value="manual">Manual</SelectItem>
  </Select>

  {/* Day of Week (shown only if weekly) */}
  {frequency === 'weekly' && (
    <Select value={dayOfWeek?.toString()} onValueChange={(v) => setDayOfWeek(parseInt(v))}>
      <SelectItem value="0">Monday</SelectItem>
      <SelectItem value="1">Tuesday</SelectItem>
      {/* ... */}
      <SelectItem value="6">Sunday</SelectItem>
    </Select>
  )}

  {/* Time of Day (shown if not manual) */}
  {frequency !== 'manual' && (
    <Input
      type="time"
      value={timeOfDay || '09:00'}
      onChange={(e) => setTimeOfDay(e.target.value)}
    />
  )}
</div>
```

---

### ContentAreaChipSelector Component

**File**: `components/podcasts/ContentAreaChipSelector.tsx`

**State**:

```typescript
const { data: allContentAreas } = useQuery({
  queryKey: ['contentAreas'],
  queryFn: () => api.contentAreas.list(),
});

const [selectedIds, setSelectedIds] = useState<number[]>(initialSelectedIds);
```

**Rendering**:

```tsx
<div className="space-y-4">
  {/* Selected Chips (draggable) */}
  <div>
    <h4 className="text-sm font-medium mb-2">
      Selected ({selectedIds.length}/{maxAreas})
    </h4>
    <div className="flex flex-wrap gap-2">
      {selectedIds.map((id) => {
        const area = allContentAreas.find((a) => a.content_area_id === id);
        return (
          <Chip
            key={id}
            icon={area.icon_name}
            label={area.name}
            selected
            onRemove={() => handleRemove(id)}
          />
        );
      })}
    </div>
  </div>

  {/* Available Chips */}
  <div>
    <h4 className="text-sm font-medium mb-2">Available</h4>
    <div className="flex flex-wrap gap-2">
      {allContentAreas
        .filter((a) => !selectedIds.includes(a.content_area_id))
        .map((area) => (
          <Chip
            key={area.content_area_id}
            icon={area.icon_name}
            label={area.name}
            disabled={selectedIds.length >= maxAreas}
            onClick={() => handleAdd(area.content_area_id)}
          />
        ))}
    </div>
  </div>
</div>
```

**Chip Component**:

```tsx
<button
  onClick={onClick}
  disabled={disabled}
  className={cn(
    'px-3 py-2 rounded-lg border-2 transition-colors',
    selected && 'bg-primary-50 border-primary-500',
    !selected && 'bg-white border-gray-200 hover:border-gray-300',
    disabled && 'opacity-50 cursor-not-allowed'
  )}
>
  <span className="mr-2">{icon}</span>
  <span className="text-sm font-medium">{label}</span>
  {selected && <X className="ml-2 h-4 w-4" onClick={onRemove} />}
</button>
```

---

### CasterCardList Component

**File**: `components/podcasts/CasterCardList.tsx`

**Data Fetching**:

```typescript
const { data: allCasters } = useQuery({
  queryKey: ['casters', 'reference'],
  queryFn: () => api.casters.listReference(),
});
```

**Rendering**:

```tsx
<div className="grid grid-cols-1 md:grid-cols-2 gap-4">
  {allCasters?.map((caster) => (
    <CasterCard
      key={caster.caster_ref_id}
      caster={caster}
      isSelected={selectedCasterIds.includes(caster.caster_ref_id)}
      onToggle={() => handleToggle(caster.caster_ref_id)}
    />
  ))}
</div>
```

---

### CasterCard Component

**File**: `components/podcasts/CasterCard.tsx`

**Props**:

```typescript
interface CasterCardProps {
  caster: {
    caster_ref_id: number;
    caster_name: string;
    caster_bio: string;
    personality_traits: string[];
    expertise_areas: string[];
    voice_sample_url: string;
  };
  isSelected: boolean;
  onToggle: () => void;
}
```

**State**:

```typescript
const [isPlayingVoice, setIsPlayingVoice] = useState(false);
const audioRef = useRef<HTMLAudioElement>(null);
```

**Rendering**:

```tsx
<div
  className={cn(
    'p-4 border-2 rounded-lg cursor-pointer transition-colors',
    isSelected && 'bg-primary-50 border-primary-500',
    !isSelected && 'bg-white border-gray-200 hover:border-gray-300'
  )}
  onClick={onToggle}
>
  <div className="flex items-start justify-between">
    <div>
      <h4 className="font-semibold">{caster.caster_name}</h4>
      <p className="text-sm text-gray-600 line-clamp-2">{caster.caster_bio}</p>
    </div>
    <Checkbox checked={isSelected} onChange={onToggle} />
  </div>

  {/* Personality Traits */}
  <div className="mt-2 flex gap-1 flex-wrap">
    <span className="text-xs text-gray-500">🧠 Personality:</span>
    {caster.personality_traits.map((trait) => (
      <span key={trait} className="text-xs bg-gray-100 px-2 py-1 rounded">
        {trait}
      </span>
    ))}
  </div>

  {/* Expertise Areas */}
  <div className="mt-2 flex gap-1 flex-wrap">
    <span className="text-xs text-gray-500">🎯 Expertise:</span>
    {caster.expertise_areas.map((area) => (
      <span key={area} className="text-xs bg-blue-100 px-2 py-1 rounded">
        {area}
      </span>
    ))}
  </div>

  {/* Voice Sample Button */}
  <Button
    variant="outline"
    size="sm"
    className="mt-3 w-full"
    onClick={(e) => {
      e.stopPropagation(); // Don't trigger card selection
      handlePlayVoice();
    }}
  >
    {isPlayingVoice ? (
      <>
        <Pause className="mr-2 h-4 w-4" />
        Pause Voice Sample
      </>
    ) : (
      <>
        <Play className="mr-2 h-4 w-4" />
        Play Voice Sample
      </>
    )}
  </Button>

  {/* Hidden Audio Element */}
  <audio
    ref={audioRef}
    src={caster.voice_sample_url}
    onEnded={() => setIsPlayingVoice(false)}
  />
</div>
```

**Voice Sample Playback**:

```typescript
const handlePlayVoice = async () => {
  if (isPlayingVoice) {
    audioRef.current?.pause();
    setIsPlayingVoice(false);
  } else {
    // Pause any other playing voice samples
    document.querySelectorAll('audio').forEach((audio) => audio.pause());

    audioRef.current?.play();
    setIsPlayingVoice(true);
  }
};
```

---

### EpisodesList Component

**File**: `components/episodes/EpisodesList.tsx`

**Data Fetching**:

```typescript
const { data: episodes } = useQuery({
  queryKey: ['episodes', podcastId, 'completed'],
  queryFn: () => api.episodes.list({ podcastId, status: 'completed' }),
});
```

**Rendering**:

```tsx
<section className="p-6">
  <h2 className="text-xl font-semibold mb-4">Completed Episodes</h2>
  <div className="space-y-3">
    {episodes?.map((episode) => (
      <EpisodeCard
        key={episode.episode_id}
        episode={episode}
        onSelect={() => handleEpisodeClick(episode.episode_id)}
      />
    ))}
  </div>
</section>
```

---

### EpisodeCard Component

**File**: `components/episodes/EpisodeCard.tsx`

**Rendering**:

```tsx
<div className="flex gap-4 p-4 border rounded-lg hover:bg-gray-50 cursor-pointer">
  {/* Waveform Thumbnail */}
  <WaveformThumbnail
    audioUrl={episode.audio_url}
    className="w-16 h-16"
  />

  {/* Metadata */}
  <div className="flex-1">
    <h3 className="font-semibold">{episode.title}</h3>
    <p className="text-sm text-gray-500">
      {formatDate(episode.created_date)} • {formatDuration(episode.audio_duration_seconds)}
    </p>
  </div>

  {/* Quick Actions */}
  <div className="flex gap-2">
    <IconButton icon={<Play />} onClick={() => handlePlay(episode)} />
    <IconButton icon={<Download />} onClick={() => handleDownload(episode)} />
    <IconButton icon={<Share />} onClick={() => handleShare(episode)} />
    <IconButton icon={<Edit />} onClick={() => handleEdit(episode)} />
    <IconButton icon={<Trash />} onClick={() => handleDelete(episode)} />
  </div>
</div>
```

---

### EpisodeDetailDrawer Component

**File**: `components/episodes/EpisodeDetailDrawer.tsx`

**Animation**: Use Framer Motion for slide-in animation

```typescript
import { motion, AnimatePresence } from 'framer-motion';

<AnimatePresence>
  {isOpen && (
    <>
      {/* Backdrop */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="fixed inset-0 bg-black/50 z-40"
        onClick={onClose}
      />

      {/* Drawer */}
      <motion.div
        initial={{ x: '100%' }}
        animate={{ x: 0 }}
        exit={{ x: '100%' }}
        transition={{ type: 'spring', damping: 30, stiffness: 300 }}
        className="fixed right-0 top-0 h-full w-[500px] bg-white z-50 shadow-xl overflow-y-auto"
      >
        <DrawerContent />
      </motion.div>
    </>
  )}
</AnimatePresence>
```

**Drawer Content**:

```tsx
<div className="p-6 space-y-6">
  {/* Header */}
  <div className="flex justify-between items-start">
    <div>
      <h2 className="text-2xl font-bold">{episode.title}</h2>
      <p className="text-sm text-gray-500">
        {formatDate(episode.created_date)} • {formatDuration(episode.audio_duration_seconds)}
      </p>
    </div>
    <Button variant="ghost" onClick={onClose}>
      <X className="h-5 w-5" />
    </Button>
  </div>

  {/* Interactive Timeline */}
  <EpisodeTimeline segments={episode.segments} />

  {/* Full Episode Audio Player */}
  <AudioPlayer audioUrl={episode.audio_url} />

  {/* Topics Overview */}
  <TopicsOverview topics={episode.topics} />

  {/* Episode Actions */}
  <EpisodeActions episode={episode} />
</div>
```

---

### EpisodeTimeline Component

**File**: `components/episodes/EpisodeTimeline.tsx`

**Visualization**: Use Wavesurfer.js or custom SVG

**State**:

```typescript
const [hoveredSegment, setHoveredSegment] = useState<number | null>(null);
const [playingSegment, setPlayingSegment] = useState<number | null>(null);
```

**Rendering**:

```tsx
<div className="space-y-2">
  <h3 className="text-sm font-medium">Episode Timeline</h3>

  {/* Timeline Visualization */}
  <div className="relative h-16 bg-gray-100 rounded-lg overflow-hidden">
    {segments.map((segment, index) => {
      const widthPercent = (segment.duration_seconds / totalDuration) * 100;
      return (
        <SegmentBlock
          key={segment.segment_id}
          segment={segment}
          widthPercent={widthPercent}
          isHovered={hoveredSegment === segment.segment_id}
          isPlaying={playingSegment === segment.segment_id}
          onHover={() => setHoveredSegment(segment.segment_id)}
          onLeave={() => setHoveredSegment(null)}
          onPlay={() => handlePlaySegment(segment)}
        />
      );
    })}
  </div>

  {/* Hover Mini Player */}
  <AnimatePresence>
    {hoveredSegment && (
      <SegmentMiniPlayer
        segment={segments.find((s) => s.segment_id === hoveredSegment)!}
        isPlaying={playingSegment === hoveredSegment}
        onPlay={() => handlePlaySegment(hoveredSegment)}
        onPause={() => setPlayingSegment(null)}
      />
    )}
  </AnimatePresence>
</div>
```

---

### SegmentBlock Component

**File**: `components/episodes/SegmentBlock.tsx`

**Color Coding by Type**:

```typescript
const getSegmentColor = (type: string) => {
  switch (type) {
    case 'intro':
    case 'outro':
      return 'bg-gray-300';
    case 'news':
      return 'bg-blue-400';
    case 'topic':
      return 'bg-green-400';
    case 'main_transition':
    case 'quick_transition':
      return 'bg-gray-500';
    default:
      return 'bg-gray-400';
  }
};
```

**Rendering**:

```tsx
<div
  style={{ width: `${widthPercent}%` }}
  className={cn(
    'h-full inline-block cursor-pointer transition-all',
    getSegmentColor(segment.segment_type),
    isHovered && 'opacity-80 scale-105',
    isPlaying && 'ring-2 ring-primary-500'
  )}
  onMouseEnter={onHover}
  onMouseLeave={onLeave}
  onClick={onPlay}
/>
```

---

### SegmentMiniPlayer Component

**File**: `components/episodes/SegmentMiniPlayer.tsx`

**Rendering**:

```tsx
<motion.div
  initial={{ opacity: 0, y: -10 }}
  animate={{ opacity: 1, y: 0 }}
  exit={{ opacity: 0, y: -10 }}
  className="bg-white border rounded-lg shadow-lg p-3"
>
  <div className="flex items-center gap-3">
    <Button
      variant="ghost"
      size="sm"
      onClick={isPlaying ? onPause : onPlay}
    >
      {isPlaying ? <Pause /> : <Play />}
    </Button>

    <div className="flex-1">
      <p className="text-sm font-medium">{segment.script_text.slice(0, 50)}...</p>
      <p className="text-xs text-gray-500">
        {formatDuration(segment.duration_seconds)}
      </p>
    </div>

    <audio
      ref={audioRef}
      src={segment.audio_url}
      onTimeUpdate={handleTimeUpdate}
      onEnded={() => setIsPlaying(false)}
    />
  </div>

  {/* Progress Bar */}
  <div className="mt-2 h-1 bg-gray-200 rounded-full overflow-hidden">
    <div
      className="h-full bg-primary-500 transition-all"
      style={{ width: `${(currentTime / segment.duration_seconds) * 100}%` }}
    />
  </div>
</motion.div>
```

---

## Responsive Design Implementation

### Breakpoint Strategy

**Tailwind CSS Breakpoints**:

```typescript
const breakpoints = {
  mobile: '0px',    // < 768px
  tablet: '768px',  // 768px - 1024px
  desktop: '1024px' // > 1024px
};
```

### Mobile Layout (<768px)

**Stack Navigation**:

```tsx
// Show sidebar OR detail, not both
{!selectedPodcastId ? (
  <PodcastListSidebar />
) : (
  <>
    <BackButton onClick={() => router.push('/dashboard/podcasts')} />
    <PodcastDetailPanel />
  </>
)}
```

**Episode Drawer**: Use bottom sheet instead of side drawer

```tsx
<Sheet open={isEpisodeOpen} onOpenChange={setIsEpisodeOpen}>
  <SheetContent side="bottom" className="h-[75vh]">
    <EpisodeDetailContent />
  </SheetContent>
</Sheet>
```

### Tablet Layout (768-1024px)

**Two-Column Split**:

```tsx
<div className="flex h-screen">
  <PodcastListSidebar className="w-[250px]" />
  <PodcastDetailPanel className="flex-1" />
</div>
```

**Episode Drawer**: Slide from right, 50% width

```tsx
<motion.div className="fixed right-0 top-0 h-full w-1/2 bg-white" />
```

### Desktop Layout (>1024px)

**Three-Zone Layout**:

```tsx
<div className="flex h-screen">
  <PodcastListSidebar className="w-[300px]" />
  <PodcastDetailPanel className="flex-1" />
  {selectedEpisodeId && (
    <EpisodeDetailDrawer className="w-[500px]" />
  )}
</div>
```

---

## State Management

### Server State (Tanstack Query)

**Query Keys**:

```typescript
const queryKeys = {
  podcasts: {
    list: (filter: string) => ['podcasts', filter],
    detail: (id: number) => ['podcast', id],
  },
  episodes: {
    list: (podcastId: number, status: string) => ['episodes', podcastId, status],
    detail: (id: number) => ['episode', id],
    segments: (id: number) => ['episode', id, 'segments'],
  },
  casters: {
    reference: ['casters', 'reference'],
  },
  contentAreas: {
    all: ['contentAreas'],
  },
};
```

**Mutations**:

```typescript
const updatePodcastMutation = useMutation({
  mutationFn: (data: PodcastUpdateRequest) =>
    api.podcasts.update(podcastId, data),
  onSuccess: () => {
    queryClient.invalidateQueries({ queryKey: ['podcast', podcastId] });
    toast.success('Podcast updated successfully');
  },
  onError: (error) => {
    toast.error('Failed to update podcast');
  },
});
```

### Client State (Zustand)

**Audio Player Store**:

```typescript
interface AudioPlayerState {
  currentEpisodeId: number | null;
  currentSegmentId: number | null;
  isPlaying: boolean;
  currentTime: number;
  duration: number;
  volume: number;

  play: (episodeId: number) => void;
  pause: () => void;
  seek: (time: number) => void;
  setVolume: (volume: number) => void;
  playSegment: (segmentId: number) => void;
}

const useAudioPlayer = create<AudioPlayerState>((set) => ({
  // ... implementation
}));
```

**UI State Store**:

```typescript
interface UIState {
  isEditMode: boolean;
  isSidebarOpen: boolean; // Mobile
  setEditMode: (value: boolean) => void;
  toggleSidebar: () => void;
}

const useUIStore = create<UIState>((set) => ({
  // ... implementation
}));
```

---

## API Integration

### API Client Setup

**File**: `lib/api/podcasts.ts`

```typescript
import { apiClient } from './client';

export const podcastsApi = {
  async getEnhancedDetail(podcastId: number) {
    const response = await apiClient.get(`/podcasts/${podcastId}`);
    return response.data;
  },

  async update(podcastId: number, data: PodcastUpdateRequest) {
    const response = await apiClient.put(`/podcasts/${podcastId}`, data);
    return response.data;
  },

  async uploadCover(podcastId: number, file: File, cropParams?: CropParams) {
    const formData = new FormData();
    formData.append('file', file);
    if (cropParams) {
      formData.append('crop_x', cropParams.x.toString());
      formData.append('crop_y', cropParams.y.toString());
      formData.append('crop_width', cropParams.width.toString());
      formData.append('crop_height', cropParams.height.toString());
    }

    const response = await apiClient.post(`/podcasts/${podcastId}/cover`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  async archive(podcastId: number) {
    await apiClient.delete(`/podcasts/${podcastId}`);
  },
};
```

### API URL Alignment Verification

**CRITICAL**: Frontend URLs must exactly match backend endpoints

```typescript
// ✅ CORRECT: Matches backend route
GET /api/v1/podcasts/123

// ❌ WRONG: Mismatched route
GET /api/v1/podcast/123  // Missing 's'
```

**Verification Test**:

```typescript
// tests/integration/api/test_endpoint_alignment.test.ts
describe('API Endpoint Alignment', () => {
  it('should match backend podcast detail endpoint', async () => {
    const response = await fetch('/api/v1/podcasts/123');
    expect(response.status).not.toBe(404); // Endpoint exists
  });
});
```

---

## TDD Requirements

### Unit Tests (Vitest + Testing Library)

**Target**: 85%+ code coverage for components and hooks

**Test Files**:
- `tests/unit/components/podcasts/PodcastHeader.test.tsx`
- `tests/unit/components/podcasts/CoverImageUpload.test.tsx`
- `tests/unit/components/podcasts/ScheduleSelector.test.tsx`
- `tests/unit/components/podcasts/ContentAreaChipSelector.test.tsx`
- `tests/unit/components/podcasts/CasterCard.test.tsx`
- `tests/unit/components/episodes/EpisodeTimeline.test.tsx`
- `tests/unit/hooks/usePodcastDetail.test.ts`
- `tests/unit/hooks/useAudioPlayer.test.ts`

**Example Test**:

```typescript
// tests/unit/components/podcasts/ScheduleSelector.test.tsx
import { render, screen, fireEvent } from '@testing-library/react';
import { ScheduleSelector } from '@/components/podcasts/ScheduleSelector';

describe('ScheduleSelector', () => {
  it('should show day selector when frequency is weekly', () => {
    const { rerender } = render(
      <ScheduleSelector
        value={{ frequency: 'daily', day_of_week: null, time_of_day: '09:00' }}
        onChange={jest.fn()}
      />
    );

    // Day selector should NOT be visible for daily
    expect(screen.queryByLabelText('Day of Week')).not.toBeInTheDocument();

    // Change to weekly
    rerender(
      <ScheduleSelector
        value={{ frequency: 'weekly', day_of_week: 0, time_of_day: '09:00' }}
        onChange={jest.fn()}
      />
    );

    // Day selector should now be visible
    expect(screen.getByLabelText('Day of Week')).toBeInTheDocument();
  });

  it('should hide time selector when frequency is manual', () => {
    render(
      <ScheduleSelector
        value={{ frequency: 'manual', day_of_week: null, time_of_day: null }}
        onChange={jest.fn()}
      />
    );

    expect(screen.queryByLabelText('Time of Day')).not.toBeInTheDocument();
  });
});
```

### E2E Tests (Playwright)

**Target**: Critical user flows covered

**Test Files**:
- `tests/e2e/podcasts/podcast-edit-flow.spec.ts`
- `tests/e2e/podcasts/cover-image-upload.spec.ts`
- `tests/e2e/episodes/episode-playback.spec.ts`
- `tests/e2e/episodes/segment-timeline.spec.ts`

**Example E2E Test**:

```typescript
// tests/e2e/podcasts/podcast-edit-flow.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Podcast Edit Flow', () => {
  test('should edit podcast details and save changes', async ({ page }) => {
    // Navigate to podcast detail
    await page.goto('/dashboard/podcasts/123');

    // Click Edit button
    await page.click('button:has-text("Edit")');

    // Edit title
    await page.fill('input[name="title"]', 'Updated Podcast Title');

    // Select content areas (click chips)
    await page.click('button:has-text("Technology")');
    await page.click('button:has-text("Business")');

    // Verify max 5 enforced
    await page.click('button:has-text("Sports")');
    await page.click('button:has-text("Health")');
    await page.click('button:has-text("Entertainment")');

    // 6th click should be disabled
    const sixthChip = page.locator('button:has-text("Politics")');
    await expect(sixthChip).toBeDisabled();

    // Save changes
    await page.click('button:has-text("Save")');

    // Verify success toast
    await expect(page.locator('.toast:has-text("Podcast updated")')).toBeVisible();

    // Verify title updated in UI
    await expect(page.locator('h1')).toHaveText('Updated Podcast Title');
  });
});
```

### Accessibility Tests

**Target**: WCAG 2.1 AA compliance

**Axe-core Integration**:

```typescript
// tests/e2e/accessibility/podcasts-accessibility.spec.ts
import { test, expect } from '@playwright/test';
import { injectAxe, checkA11y } from 'axe-playwright';

test.describe('Podcast View Accessibility', () => {
  test('should have no accessibility violations', async ({ page }) => {
    await page.goto('/dashboard/podcasts/123');
    await injectAxe(page);

    // Check entire page
    await checkA11y(page, null, {
      detailedReport: true,
      detailedReportOptions: {
        html: true,
      },
    });
  });

  test('should be keyboard navigable', async ({ page }) => {
    await page.goto('/dashboard/podcasts/123');

    // Tab through interactive elements
    await page.keyboard.press('Tab'); // Edit button
    await expect(page.locator('button:has-text("Edit")')).toBeFocused();

    await page.keyboard.press('Tab'); // First episode card
    await page.keyboard.press('Enter'); // Open episode drawer

    // Episode drawer should open
    await expect(page.locator('[role="dialog"]')).toBeVisible();

    // Escape should close
    await page.keyboard.press('Escape');
    await expect(page.locator('[role="dialog"]')).not.toBeVisible();
  });
});
```

---

## Accessibility Implementation

### Keyboard Navigation

**Focus Management**:

```tsx
// Focus trap in modal
import { FocusTrap } from '@/components/ui/FocusTrap';

<FocusTrap isActive={isModalOpen}>
  <Dialog>
    <DialogContent />
  </Dialog>
</FocusTrap>
```

**Tab Order**:

```tsx
// Logical tab order with tabIndex
<div>
  <input tabIndex={1} />
  <button tabIndex={2}>Save</button>
  <button tabIndex={3}>Cancel</button>
</div>
```

### ARIA Labels

**Icon Buttons**:

```tsx
<button aria-label="Play episode">
  <Play className="h-5 w-5" />
</button>

<button aria-label="Download episode">
  <Download className="h-5 w-5" />
</button>
```

**Dynamic Content**:

```tsx
<div aria-live="polite" aria-atomic="true">
  {uploadProgress && `Upload progress: ${uploadProgress}%`}
</div>
```

### Screen Reader Announcements

**Route Changes**:

```tsx
useEffect(() => {
  // Announce page change to screen readers
  const announcement = document.getElementById('route-announcement');
  if (announcement) {
    announcement.textContent = `Navigated to ${document.title}`;
  }
}, [pathname]);
```

**Hidden Announcement Element**:

```tsx
<div
  id="route-announcement"
  className="sr-only"
  role="status"
  aria-live="polite"
  aria-atomic="true"
/>
```

---

## Performance Optimization

### Code Splitting

**Dynamic Imports**:

```tsx
// Lazy load heavy components
const EpisodeDetailDrawer = dynamic(
  () => import('@/components/episodes/EpisodeDetailDrawer'),
  { ssr: false }
);

const ImageCropModal = dynamic(
  () => import('@/components/podcasts/ImageCropModal'),
  { loading: () => <Spinner /> }
);
```

### Image Optimization

**Next.js Image Component**:

```tsx
import Image from 'next/image';

<Image
  src={podcast.cover_image_url}
  alt={podcast.title}
  width={256}
  height={256}
  className="rounded-lg"
  loading="lazy"
/>
```

### Query Optimization

**Prefetching**:

```tsx
// Prefetch episode detail on hover
<EpisodeCard
  onMouseEnter={() => {
    queryClient.prefetchQuery({
      queryKey: ['episode', episode.episode_id, 'segments'],
      queryFn: () => api.episodes.getSegments(episode.episode_id),
    });
  }}
/>
```

**Stale-While-Revalidate**:

```tsx
useQuery({
  queryKey: ['podcast', podcastId],
  queryFn: () => api.podcasts.getDetail(podcastId),
  staleTime: 5 * 60 * 1000, // 5 minutes
  cacheTime: 10 * 60 * 1000, // 10 minutes
});
```

---

## Implementation Checklist

### Pre-Implementation

- [ ] Read F058-Overview-Enhanced-Podcast-View.md
- [ ] Read F058-Backend-Enhanced-Podcast-View.md (API contracts)
- [ ] Read docs/frontend-architecture.md
- [ ] Read CLAUDE.md (TDD requirements)

### TDD Workflow

**For each component**:

1. **🔴 RED: Write failing test**
   - [ ] Write component test
   - [ ] Run test, verify failure
   - [ ] Commit: "test: add failing test for {component}"

2. **🟢 GREEN: Implement component**
   - [ ] Build component to pass test
   - [ ] Run test, verify pass
   - [ ] Commit: "feat: implement {component}"

3. **🔵 REFACTOR: Clean up**
   - [ ] Refactor for clarity
   - [ ] Verify tests still pass
   - [ ] Commit: "refactor: improve {component}"

### Component Implementation Order

- [ ] PodcastListSidebar + PodcastListItem
- [ ] PodcastHeader (view mode)
- [ ] ScheduleSelector
- [ ] ContentAreaChipSelector
- [ ] CasterCard + CasterCardList
- [ ] CoverImageUpload + ImageCropModal
- [ ] PodcastEditForm (integrates above components)
- [ ] EpisodesList + EpisodeCard
- [ ] EpisodeTimeline + SegmentBlock
- [ ] SegmentMiniPlayer
- [ ] AudioPlayer (full episode)
- [ ] TopicsOverview
- [ ] EpisodeDetailDrawer (integrates above components)
- [ ] ShareDialog

### Page Implementation Order

- [ ] `/dashboard/podcasts` (index page)
- [ ] `/dashboard/podcasts/[podcastId]` (detail page)
- [ ] `/dashboard/podcasts/[podcastId]/[episodeId]` (episode drawer)

### Testing

- [ ] Unit tests: 85%+ coverage
- [ ] E2E tests: All critical flows
- [ ] Accessibility tests: WCAG 2.1 AA compliance
- [ ] API alignment verification tests
- [ ] Responsive design tests (mobile/tablet/desktop)
- [ ] Run full test suite: `npm run test`

### Documentation

- [ ] Generate implementation report: `docs/reports/F058-Frontend-implementation-report.md`

---

## Definition of Done

**Feature F058-Frontend is complete when**:

✅ All components implemented with TDD
✅ All pages and routes implemented
✅ Unit test coverage >= 85%
✅ E2E tests cover critical user flows
✅ Accessibility tests pass (WCAG 2.1 AA)
✅ API URLs match backend exactly (verified in tests)
✅ Responsive design works on mobile/tablet/desktop
✅ Voice sample playback works with fallback
✅ Cover image upload + crop works end-to-end
✅ Content area chip selector enforces max 5
✅ Schedule selector shows/hides fields correctly
✅ Interactive timeline plays segments on hover
✅ Episode drawer slides in smoothly
✅ All animations smooth (60fps)
✅ All tests passing (Vitest + Playwright)
✅ Linter passes (ESLint)
✅ Type checker passes (TypeScript)
✅ Performance: Core Web Vitals meet targets
✅ Implementation report generated

---

**Document Status**: Ready for Implementation
**Approved By**: [To be filled after review]
**Implementation Start**: [To be scheduled]
