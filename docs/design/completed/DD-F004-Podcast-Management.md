# DD-F004: Podcast Management & CRUD

**Module**: Frontend Module 4 - Podcast Management & CRUD
**Status**: Design Complete
**Priority**: High (P0 - Critical for Launch)
**Complexity**: Large (2-3 weeks)
**Dependencies**: DD-F001 (Headers & Navigation), DD-F002 (Auth), DD-F003 (Dashboard)

---

## Table of Contents

1. [Overview](#overview)
2. [User Stories](#user-stories)
3. [Data Model Changes](#data-model-changes)
4. [Component Architecture](#component-architecture)
5. [Page Specifications](#page-specifications)
6. [Component Specifications](#component-specifications)
7. [State Management](#state-management)
8. [Form Validation](#form-validation)
9. [Mock Data](#mock-data)
10. [Test Specifications](#test-specifications)
11. [Accessibility Requirements](#accessibility-requirements)
12. [Implementation Checklist](#implementation-checklist)

---

## Overview

### Purpose

Module 4 provides comprehensive podcast management functionality, allowing users to:
- View all their podcasts in a card grid layout
- Create new podcasts via a 5-step wizard
- View detailed podcast information
- Edit existing podcasts
- Activate/archive podcasts
- Manage podcast cover images with file upload

### Key Features

1. **Podcast List Page** - Card grid showing all user's podcasts
2. **Create Podcast Wizard** - 5-step form with validation and review
3. **Podcast Detail Page** - View all podcast settings and statistics
4. **Edit Podcast** - Modify existing podcast via same wizard
5. **Content Areas System** - User-friendly topic selection instead of raw RSS feeds
6. **Cover Image Upload** - Custom podcast artwork with preview
7. **Active/Archived Status** - Deactivate podcasts without deletion

### Design Philosophy

- **User-centric content selection**: Users choose content areas ("Tech & AI", "Gardening"), not RSS feeds
- **Wizard-driven creation**: Multi-step form breaks complexity into manageable steps
- **Visual consistency**: Follows DD-F003 dashboard mockup design patterns
- **Progressive disclosure**: Show information when needed, avoid overwhelming users
- **Forgiving UX**: Save as draft, edit any step in wizard, clear validation messages

---

## User Stories

### US-F004-1: View My Podcasts

**As a** PodForger user
**I want to** view all my podcasts in a visual card grid
**So that** I can quickly browse and access my podcast configurations

**Acceptance Criteria**:
- ✅ Podcasts displayed as cards in responsive grid
- ✅ Each card shows: cover image, title, episode count, status (active/archived)
- ✅ Empty state displayed when user has no podcasts ("Create your first podcast!")
- ✅ Loading state with skeleton cards
- ✅ Cards clickable to navigate to podcast detail page
- ✅ "Create Podcast" button prominent in header
- ✅ Grid responsive: 1 column (mobile), 2 columns (tablet), 3 columns (desktop)

---

### US-F004-2: Create Podcast via Wizard

**As a** PodForger user
**I want to** create a new podcast through a guided wizard
**So that** I can configure my podcast settings step-by-step without feeling overwhelmed

**Acceptance Criteria**:
- ✅ 5-step wizard: Basic Info → Episode Config → Casters → Content Areas → Review
- ✅ Progress indicator shows current step (1/5, 2/5, etc.)
- ✅ Each step validates before allowing "Next"
- ✅ "Back" button to review/edit previous steps
- ✅ Step 1 (Basic Info): Title, Description, Language, Cover Image upload
- ✅ Step 2 (Episode Config): Target Duration, Segment Mix, Frequency, Schedule
- ✅ Step 3 (Casters): Select host caster (required), optional guest casters
- ✅ Step 4 (Content Areas): Select 1-5 content areas from cards ("Tech & AI", "Gardening", etc.)
- ✅ Step 5 (Review): Summary of all settings with "Edit" buttons for each section
- ✅ Review step offers "Save as Draft" or "Create & Activate"
- ✅ Success confirmation with redirect to podcast list
- ✅ Form state persists during wizard (doesn't lose data when navigating back)

---

### US-F004-3: View Podcast Details

**As a** PodForger user
**I want to** view comprehensive details about my podcast
**So that** I can see all settings, statistics, and recent episodes in one place

**Acceptance Criteria**:
- ✅ Podcast detail page shows all metadata
- ✅ Metadata section: Cover image, title, description, language, creation date, status
- ✅ Episode statistics: Total episodes, published count, draft count, generating count
- ✅ Content areas displayed as tags/pills
- ✅ Caster assignments shown with avatars (host + guests)
- ✅ Episode configuration displayed (duration, frequency, schedule)
- ✅ "Edit Podcast" button opens edit wizard
- ✅ "View Episodes" button navigates to episode list
- ✅ Active/Archived status toggle
- ✅ Delete button with confirmation dialog

---

### US-F004-4: Edit Existing Podcast

**As a** PodForger user
**I want to** edit my podcast settings
**So that** I can update configuration as my needs change

**Acceptance Criteria**:
- ✅ Edit opens same wizard as create, pre-filled with current values
- ✅ All 5 steps editable
- ✅ Cover image shows current image with option to change
- ✅ Validation same as create wizard
- ✅ Changes saved on "Update Podcast" button
- ✅ Confirmation toast on successful update
- ✅ Redirect back to podcast detail page

---

### US-F004-5: Manage Podcast Status

**As a** PodForger user
**I want to** activate or archive my podcasts
**So that** I can pause episode generation without losing my configuration

**Acceptance Criteria**:
- ✅ Active podcasts generate episodes automatically (if scheduled)
- ✅ Archived podcasts do not generate new episodes
- ✅ Status toggle on podcast detail page
- ✅ Confirmation dialog when archiving: "This will stop automatic episode generation. You can reactivate anytime."
- ✅ Archived podcasts shown with "Archived" badge in podcast list
- ✅ Filter in podcast list: "All", "Active", "Archived"

---

## Data Model Changes

### New Table: `content_areas`

Admin-configurable content areas that users select instead of raw RSS feeds.

```sql
CREATE TABLE content_areas (
    content_area_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    slug VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    icon_name VARCHAR(50), -- Optional: icon identifier for UI
    display_order INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Example seed data
INSERT INTO content_areas (name, slug, description, display_order, is_active) VALUES
('Tech & AI', 'tech-ai', 'Technology news, artificial intelligence, and software development', 1, true),
('Gardening', 'gardening', 'Gardening tips, plant care, and landscaping', 2, true),
('Home Renovations', 'home-renovations', 'DIY home improvement, renovation projects, and interior design', 3, true),
('Finance & Investing', 'finance-investing', 'Personal finance, stock market, and investment strategies', 4, true),
('Health & Fitness', 'health-fitness', 'Wellness, exercise, nutrition, and mental health', 5, true);
```

### New Junction Table: `podcast_content_areas`

Maps podcasts to selected content areas (1-5 per podcast).

```sql
CREATE TABLE podcast_content_areas (
    podcast_content_area_id SERIAL PRIMARY KEY,
    podcast_id INTEGER NOT NULL REFERENCES podcasts(podcast_id) ON DELETE CASCADE,
    content_area_id INTEGER NOT NULL REFERENCES content_areas(content_area_id) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(podcast_id, content_area_id)
);

CREATE INDEX idx_podcast_content_areas_podcast ON podcast_content_areas(podcast_id);
CREATE INDEX idx_podcast_content_areas_content_area ON podcast_content_areas(content_area_id);
```

### New Junction Table: `content_area_rss_sources`

Backend mapping of content areas to RSS sources (admin-managed, invisible to users).

```sql
CREATE TABLE content_area_rss_sources (
    content_area_rss_source_id SERIAL PRIMARY KEY,
    content_area_id INTEGER NOT NULL REFERENCES content_areas(content_area_id) ON DELETE CASCADE,
    rss_source_id INTEGER NOT NULL REFERENCES rss_sources(rss_source_id) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(content_area_id, rss_source_id)
);

CREATE INDEX idx_content_area_rss_sources_area ON content_area_rss_sources(content_area_id);
CREATE INDEX idx_content_area_rss_sources_rss ON content_area_rss_sources(rss_source_id);
```

### Updated Table: `podcasts`

Add fields for cover image and active/archived status.

```sql
ALTER TABLE podcasts
ADD COLUMN cover_image_url VARCHAR(500),
ADD COLUMN status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'archived')),
ADD COLUMN archived_at TIMESTAMP;

-- Update existing podcasts to default active
UPDATE podcasts SET status = 'active' WHERE status IS NULL;
```

---

## Component Architecture

### Page Components

1. **`app/podcasts/page.tsx`** - Podcast List Page (server component)
2. **`app/podcasts/new/page.tsx`** - Create Podcast Wizard Page
3. **`app/podcasts/[id]/page.tsx`** - Podcast Detail Page
4. **`app/podcasts/[id]/edit/page.tsx`** - Edit Podcast Page (reuses wizard)

### Feature Components

5. **`components/podcasts/PodcastCard.tsx`** - Individual podcast card
6. **`components/podcasts/PodcastGrid.tsx`** - Responsive grid of podcast cards
7. **`components/podcasts/CreatePodcastWizard.tsx`** - Main wizard orchestrator
8. **`components/podcasts/wizard/Step1BasicInfo.tsx`** - Basic info step
9. **`components/podcasts/wizard/Step2EpisodeConfig.tsx`** - Episode config step
10. **`components/podcasts/wizard/Step3Casters.tsx`** - Caster selection step
11. **`components/podcasts/wizard/Step4ContentAreas.tsx`** - Content areas step
12. **`components/podcasts/wizard/Step5Review.tsx`** - Review & confirm step
13. **`components/podcasts/wizard/WizardProgress.tsx`** - Progress indicator
14. **`components/podcasts/PodcastDetailHeader.tsx`** - Detail page header
15. **`components/podcasts/PodcastStats.tsx`** - Episode statistics display
16. **`components/podcasts/ContentAreaCard.tsx`** - Selectable content area card
17. **`components/podcasts/CoverImageUpload.tsx`** - Image upload with preview
18. **`components/podcasts/NoPodcastsEmptyState.tsx`** - Empty state component
19. **`components/shared/StatusBadge.tsx`** - Active/Archived badge (reusable)
20. **`components/shared/ConfirmDialog.tsx`** - Confirmation dialog (reusable)

### Utility Components

21. **`lib/hooks/usePodcasts.ts`** - TanStack Query hooks for podcast CRUD
22. **`lib/hooks/useContentAreas.ts`** - Query hook for content areas
23. **`lib/hooks/useCasters.ts`** - Query hook for available casters
24. **`lib/hooks/useImageUpload.ts`** - Image upload handler
25. **`lib/validation/podcast-schemas.ts`** - Zod schemas for validation
26. **`lib/utils/podcast.ts`** - Podcast helper functions

---

## Page Specifications

### 1. Podcast List Page (`/podcasts`)

**Purpose**: Display all user's podcasts in a card grid with filters and create button.

**Layout**:
```tsx
<Page>
  <Header>
    <h1>My Podcasts</h1>
    <FilterTabs> {/* All, Active, Archived */}
    <CreateButton>Create Podcast</CreateButton>
  </Header>

  {loading ? (
    <SkeletonGrid />
  ) : podcasts.length === 0 ? (
    <NoPodcastsEmptyState />
  ) : (
    <PodcastGrid podcasts={filteredPodcasts} />
  )}
</Page>
```

**Data Fetching**:
- Server component fetches user's podcasts
- Client-side filtering by status (All/Active/Archived)
- TanStack Query for real-time updates

**Responsive Grid**:
- Mobile (< 640px): 1 column
- Tablet (640px - 1024px): 2 columns
- Desktop (> 1024px): 3 columns
- Gap: `gap-6`

**Test IDs**:
- `data-testid="podcasts-page"`
- `data-testid="podcasts-filter-tabs"`
- `data-testid="create-podcast-button"`
- `data-testid="podcast-grid"`
- `data-testid="no-podcasts-empty-state"`

---

### 2. Create Podcast Wizard (`/podcasts/new`)

**Purpose**: Guide users through 5-step podcast creation process.

**Wizard State Management**:
```typescript
interface WizardState {
  currentStep: 1 | 2 | 3 | 4 | 5;
  formData: {
    // Step 1
    title: string;
    description: string;
    language: string;
    coverImageFile?: File;
    coverImagePreview?: string;

    // Step 2
    targetDurationMinutes: number; // 10-60
    segmentMix: {
      includeIntro: boolean;
      includeNews: boolean;
      includeTopics: boolean;
      includeOutro: boolean;
    };
    episodeFrequency: 'daily' | 'weekly' | 'manual';
    publicationSchedule?: {
      dayOfWeek?: number; // 0-6
      timeOfDay?: string; // HH:MM
    };

    // Step 3
    hostCasterId: number;
    guestCasterIds: number[];

    // Step 4
    contentAreaIds: number[]; // 1-5 selections
  };
  errors: Record<string, string>;
  isDraft: boolean;
}
```

**Progress Indicator**:
```tsx
<WizardProgress currentStep={2} totalSteps={5} />
// Renders: "Step 2 of 5: Episode Configuration"
// Visual: [●]—[●]—[○]—[○]—[○]
```

**Navigation**:
- "Back" button (disabled on step 1)
- "Next" button (validates current step)
- "Save Draft" button (available on all steps)
- "Cancel" button (confirmation dialog)

**Test IDs**:
- `data-testid="create-podcast-wizard"`
- `data-testid="wizard-progress"`
- `data-testid="wizard-step-{1-5}"`
- `data-testid="wizard-back-button"`
- `data-testid="wizard-next-button"`
- `data-testid="wizard-save-draft-button"`

---

### 3. Podcast Detail Page (`/podcasts/[id]`)

**Purpose**: Display comprehensive podcast information and provide management actions.

**Layout**:
```tsx
<Page>
  <PodcastDetailHeader
    podcast={podcast}
    onEdit={() => router.push(`/podcasts/${id}/edit`)}
    onToggleStatus={handleToggleStatus}
    onDelete={handleDelete}
  />

  <Grid className="grid-cols-1 lg:grid-cols-2 gap-6 mt-8">
    <Card>
      <h3>Podcast Information</h3>
      <MetadataList>
        <Item label="Language" value={podcast.language} />
        <Item label="Created" value={formatDate(podcast.createdAt)} />
        <Item label="Status" value={<StatusBadge status={podcast.status} />} />
      </MetadataList>

      <h4 className="mt-4">Content Areas</h4>
      <ContentAreaTags areas={podcast.contentAreas} />
    </Card>

    <Card>
      <h3>Episode Statistics</h3>
      <PodcastStats stats={podcast.stats} />
    </Card>

    <Card>
      <h3>Casters</h3>
      <CasterList host={podcast.host} guests={podcast.guests} />
    </Card>

    <Card>
      <h3>Episode Configuration</h3>
      <ConfigurationDisplay config={podcast.config} />
    </Card>
  </Grid>

  <Section className="mt-8">
    <h3>Recent Episodes</h3>
    <EpisodeList episodes={recentEpisodes} limit={5} />
    <Button variant="outline" onClick={() => router.push(`/episodes?podcast=${id}`)}>
      View All Episodes
    </Button>
  </Section>
</Page>
```

**Data Fetching**:
- Fetch podcast with all relationships (content areas, casters, stats)
- Fetch recent 5 episodes
- TanStack Query with automatic refetch on focus

**Actions**:
- Edit Podcast (opens edit wizard)
- Toggle Status (Active ↔ Archived with confirmation)
- Delete Podcast (confirmation dialog with warning)
- View All Episodes (navigates to episodes page with filter)

**Test IDs**:
- `data-testid="podcast-detail-page"`
- `data-testid="podcast-detail-header"`
- `data-testid="podcast-stats"`
- `data-testid="content-area-tags"`
- `data-testid="caster-list"`
- `data-testid="recent-episodes"`

---

## Component Specifications

### 1. PodcastCard.tsx

**Purpose**: Display individual podcast as a card in grid.

**Props**:
```typescript
interface PodcastCardProps {
  podcast: {
    podcastId: number;
    title: string;
    coverImageUrl?: string;
    episodeCount: number;
    status: 'active' | 'archived';
  };
  onClick?: (podcastId: number) => void;
  className?: string;
}
```

**Visual Spec**:
```tsx
<Card
  className="cursor-pointer hover:shadow-lg transition-shadow"
  onClick={() => onClick(podcast.podcastId)}
  data-testid="podcast-card"
>
  <div className="aspect-square relative">
    {podcast.coverImageUrl ? (
      <Image
        src={podcast.coverImageUrl}
        alt={podcast.title}
        fill
        className="object-cover rounded-t-lg"
      />
    ) : (
      <div className="w-full h-full bg-gradient-to-br from-purple-500 to-pink-500 flex items-center justify-center">
        <Mic className="w-16 h-16 text-white opacity-50" />
      </div>
    )}

    {podcast.status === 'archived' && (
      <StatusBadge
        status="archived"
        className="absolute top-2 right-2"
      />
    )}
  </div>

  <CardContent className="p-4">
    <h3 className="font-semibold text-lg truncate">
      {podcast.title}
    </h3>

    <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
      {podcast.episodeCount} {podcast.episodeCount === 1 ? 'episode' : 'episodes'}
    </p>
  </CardContent>
</Card>
```

**Responsive**:
- Card width fills grid column (100%)
- Square aspect ratio for cover image
- Text truncates on overflow

**Accessibility**:
- Keyboard navigable (tab to focus, enter to click)
- `aria-label`: "Podcast: {title}, {episodeCount} episodes, {status}"

---

### 2. CreatePodcastWizard.tsx

**Purpose**: Orchestrate 5-step wizard with state management and navigation.

**Props**:
```typescript
interface CreatePodcastWizardProps {
  mode: 'create' | 'edit';
  initialData?: Partial<WizardState['formData']>;
  podcastId?: number; // Required for edit mode
}
```

**State Management**:
```typescript
const [wizardState, setWizardState] = useState<WizardState>({
  currentStep: 1,
  formData: initialData || getDefaultFormData(),
  errors: {},
  isDraft: false,
});

const goToStep = (step: number) => {
  // Validate current step before moving forward
  if (step > wizardState.currentStep) {
    const validation = validateStep(wizardState.currentStep, wizardState.formData);
    if (!validation.isValid) {
      setWizardState(prev => ({ ...prev, errors: validation.errors }));
      return;
    }
  }

  setWizardState(prev => ({ ...prev, currentStep: step as any, errors: {} }));
};

const handleNext = () => goToStep(wizardState.currentStep + 1);
const handleBack = () => goToStep(wizardState.currentStep - 1);

const handleSaveDraft = async () => {
  setWizardState(prev => ({ ...prev, isDraft: true }));
  await savePodcast({ ...wizardState.formData, status: 'draft' });
  router.push('/podcasts');
};

const handleSubmit = async () => {
  setWizardState(prev => ({ ...prev, isDraft: false }));
  await savePodcast({ ...wizardState.formData, status: 'active' });
  router.push('/podcasts');
};
```

**Render Logic**:
```tsx
<div className="max-w-3xl mx-auto p-6" data-testid="create-podcast-wizard">
  <WizardProgress currentStep={wizardState.currentStep} totalSteps={5} />

  <Card className="mt-6">
    {wizardState.currentStep === 1 && (
      <Step1BasicInfo
        data={wizardState.formData}
        errors={wizardState.errors}
        onChange={(updates) => updateFormData(updates)}
      />
    )}

    {wizardState.currentStep === 2 && (
      <Step2EpisodeConfig
        data={wizardState.formData}
        errors={wizardState.errors}
        onChange={(updates) => updateFormData(updates)}
      />
    )}

    {/* Steps 3, 4, 5... */}
  </Card>

  <div className="flex justify-between mt-6">
    <div>
      <Button variant="outline" onClick={handleCancel}>
        Cancel
      </Button>
      <Button variant="secondary" onClick={handleSaveDraft} className="ml-2">
        Save Draft
      </Button>
    </div>

    <div>
      <Button
        variant="outline"
        onClick={handleBack}
        disabled={wizardState.currentStep === 1}
      >
        Back
      </Button>

      {wizardState.currentStep < 5 ? (
        <Button onClick={handleNext} className="ml-2">
          Next
        </Button>
      ) : (
        <Button onClick={handleSubmit} className="ml-2">
          {mode === 'create' ? 'Create Podcast' : 'Update Podcast'}
        </Button>
      )}
    </div>
  </div>
</div>
```

---

### 3. Step1BasicInfo.tsx

**Purpose**: Collect basic podcast information (title, description, language, cover image).

**Props**:
```typescript
interface Step1BasicInfoProps {
  data: Pick<WizardState['formData'], 'title' | 'description' | 'language' | 'coverImageFile' | 'coverImagePreview'>;
  errors: Record<string, string>;
  onChange: (updates: Partial<WizardState['formData']>) => void;
}
```

**Fields**:
```tsx
<div className="space-y-6" data-testid="wizard-step-1">
  <h2 className="text-2xl font-bold">Basic Information</h2>
  <p className="text-gray-600">Tell us about your podcast</p>

  {/* Cover Image Upload */}
  <CoverImageUpload
    preview={data.coverImagePreview}
    onFileSelect={(file, preview) => onChange({
      coverImageFile: file,
      coverImagePreview: preview
    })}
    error={errors.coverImage}
  />

  {/* Title */}
  <div>
    <Label htmlFor="title">
      Podcast Title <span className="text-red-500">*</span>
    </Label>
    <Input
      id="title"
      value={data.title}
      onChange={(e) => onChange({ title: e.target.value })}
      placeholder="My Awesome Podcast"
      error={errors.title}
      maxLength={100}
    />
    {errors.title && <ErrorMessage>{errors.title}</ErrorMessage>}
  </div>

  {/* Description */}
  <div>
    <Label htmlFor="description">
      Description <span className="text-red-500">*</span>
    </Label>
    <Textarea
      id="description"
      value={data.description}
      onChange={(e) => onChange({ description: e.target.value })}
      placeholder="A brief description of your podcast..."
      rows={4}
      error={errors.description}
      maxLength={500}
    />
    <p className="text-sm text-gray-500 mt-1">
      {data.description.length}/500 characters
    </p>
    {errors.description && <ErrorMessage>{errors.description}</ErrorMessage>}
  </div>

  {/* Language */}
  <div>
    <Label htmlFor="language">
      Primary Language <span className="text-red-500">*</span>
    </Label>
    <Select
      id="language"
      value={data.language}
      onValueChange={(value) => onChange({ language: value })}
      error={errors.language}
    >
      <SelectTrigger>
        <SelectValue placeholder="Select language" />
      </SelectTrigger>
      <SelectContent>
        <SelectItem value="en">English</SelectItem>
        <SelectItem value="es">Spanish</SelectItem>
        <SelectItem value="fr">French</SelectItem>
        <SelectItem value="de">German</SelectItem>
        <SelectItem value="it">Italian</SelectItem>
        <SelectItem value="pt">Portuguese</SelectItem>
      </SelectContent>
    </Select>
    {errors.language && <ErrorMessage>{errors.language}</ErrorMessage>}
  </div>
</div>
```

**Validation**:
- Title: Required, 3-100 characters, unique per user
- Description: Required, 10-500 characters
- Language: Required, must be valid language code
- Cover Image: Optional, max 5MB, jpg/png only

---

### 4. Step2EpisodeConfig.tsx

**Purpose**: Configure episode generation settings (duration, segments, frequency, schedule).

**Props**:
```typescript
interface Step2EpisodeConfigProps {
  data: Pick<WizardState['formData'], 'targetDurationMinutes' | 'segmentMix' | 'episodeFrequency' | 'publicationSchedule'>;
  errors: Record<string, string>;
  onChange: (updates: Partial<WizardState['formData']>) => void;
}
```

**Fields**:
```tsx
<div className="space-y-6" data-testid="wizard-step-2">
  <h2 className="text-2xl font-bold">Episode Configuration</h2>
  <p className="text-gray-600">How should episodes be generated?</p>

  {/* Target Duration */}
  <div>
    <Label htmlFor="duration">
      Target Episode Duration <span className="text-red-500">*</span>
    </Label>
    <Select
      id="duration"
      value={data.targetDurationMinutes.toString()}
      onValueChange={(value) => onChange({ targetDurationMinutes: parseInt(value) })}
    >
      <SelectTrigger>
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        <SelectItem value="10">10 minutes</SelectItem>
        <SelectItem value="15">15 minutes</SelectItem>
        <SelectItem value="20">20 minutes</SelectItem>
        <SelectItem value="30">30 minutes</SelectItem>
        <SelectItem value="45">45 minutes</SelectItem>
        <SelectItem value="60">60 minutes</SelectItem>
      </SelectContent>
    </Select>
    <p className="text-sm text-gray-500 mt-1">
      Approximate length for generated episodes
    </p>
  </div>

  {/* Segment Mix */}
  <div>
    <Label>Episode Segments</Label>
    <p className="text-sm text-gray-500 mb-3">
      Choose which segments to include in episodes
    </p>

    <div className="space-y-2">
      <Checkbox
        id="include-intro"
        checked={data.segmentMix.includeIntro}
        onCheckedChange={(checked) => onChange({
          segmentMix: { ...data.segmentMix, includeIntro: !!checked }
        })}
        label="Intro - Welcome and topic preview"
      />

      <Checkbox
        id="include-news"
        checked={data.segmentMix.includeNews}
        onCheckedChange={(checked) => onChange({
          segmentMix: { ...data.segmentMix, includeNews: !!checked }
        })}
        label="News - Brief news highlights from your content areas"
      />

      <Checkbox
        id="include-topics"
        checked={data.segmentMix.includeTopics}
        onCheckedChange={(checked) => onChange({
          segmentMix: { ...data.segmentMix, includeTopics: !!checked }
        })}
        label="Topics - In-depth discussion of main topics"
      />

      <Checkbox
        id="include-outro"
        checked={data.segmentMix.includeOutro}
        onCheckedChange={(checked) => onChange({
          segmentMix: { ...data.segmentMix, includeOutro: !!checked }
        })}
        label="Outro - Closing and next episode preview"
      />
    </div>
  </div>

  {/* Episode Frequency */}
  <div>
    <Label htmlFor="frequency">
      Episode Frequency <span className="text-red-500">*</span>
    </Label>
    <RadioGroup
      value={data.episodeFrequency}
      onValueChange={(value: any) => onChange({ episodeFrequency: value })}
    >
      <RadioGroupItem value="daily" label="Daily" description="Generate new episode every day" />
      <RadioGroupItem value="weekly" label="Weekly" description="Generate new episode once per week" />
      <RadioGroupItem value="manual" label="Manual" description="I'll manually trigger episode generation" />
    </RadioGroup>
  </div>

  {/* Publication Schedule (shown only if daily/weekly) */}
  {data.episodeFrequency !== 'manual' && (
    <div>
      <Label>Publication Schedule</Label>
      <p className="text-sm text-gray-500 mb-3">
        When should episodes be generated?
      </p>

      {data.episodeFrequency === 'weekly' && (
        <Select
          value={data.publicationSchedule?.dayOfWeek?.toString()}
          onValueChange={(value) => onChange({
            publicationSchedule: {
              ...data.publicationSchedule,
              dayOfWeek: parseInt(value)
            }
          })}
        >
          <SelectTrigger>
            <SelectValue placeholder="Select day" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="0">Sunday</SelectItem>
            <SelectItem value="1">Monday</SelectItem>
            <SelectItem value="2">Tuesday</SelectItem>
            <SelectItem value="3">Wednesday</SelectItem>
            <SelectItem value="4">Thursday</SelectItem>
            <SelectItem value="5">Friday</SelectItem>
            <SelectItem value="6">Saturday</SelectItem>
          </SelectContent>
        </Select>
      )}

      <Input
        type="time"
        value={data.publicationSchedule?.timeOfDay || '09:00'}
        onChange={(e) => onChange({
          publicationSchedule: {
            ...data.publicationSchedule,
            timeOfDay: e.target.value
          }
        })}
        className="mt-2"
      />
    </div>
  )}
</div>
```

**Validation**:
- Target Duration: Required, must be 10-60 minutes
- Segment Mix: At least one segment must be selected
- Frequency: Required
- Schedule: Required if frequency is daily/weekly

---

### 5. Step3Casters.tsx

**Purpose**: Select host caster (required) and optional guest casters from available casters.

**Props**:
```typescript
interface Step3CastersProps {
  data: Pick<WizardState['formData'], 'hostCasterId' | 'guestCasterIds'>;
  errors: Record<string, string>;
  onChange: (updates: Partial<WizardState['formData']>) => void;
}
```

**Data Fetching**:
```typescript
const { data: casters, isLoading } = useCasters();
// Returns: Array of { casterId, name, avatarUrl, voiceDescription }
```

**Fields**:
```tsx
<div className="space-y-6" data-testid="wizard-step-3">
  <h2 className="text-2xl font-bold">Select Casters</h2>
  <p className="text-gray-600">Choose the voices for your podcast</p>

  {/* Host Caster */}
  <div>
    <Label>
      Host Caster <span className="text-red-500">*</span>
    </Label>
    <p className="text-sm text-gray-500 mb-3">
      The primary voice for your podcast
    </p>

    {isLoading ? (
      <SkeletonCasterCards count={3} />
    ) : (
      <RadioGroup
        value={data.hostCasterId?.toString()}
        onValueChange={(value) => onChange({ hostCasterId: parseInt(value) })}
        className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
      >
        {casters.map(caster => (
          <CasterCard
            key={caster.casterId}
            caster={caster}
            selected={data.hostCasterId === caster.casterId}
            role="host"
          />
        ))}
      </RadioGroup>
    )}
    {errors.hostCasterId && <ErrorMessage>{errors.hostCasterId}</ErrorMessage>}
  </div>

  {/* Guest Casters */}
  <div>
    <Label>Guest Casters (Optional)</Label>
    <p className="text-sm text-gray-500 mb-3">
      Additional voices that may join discussions
    </p>

    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {casters
        .filter(c => c.casterId !== data.hostCasterId)
        .map(caster => (
          <CasterCard
            key={caster.casterId}
            caster={caster}
            selected={data.guestCasterIds.includes(caster.casterId)}
            role="guest"
            onToggle={() => {
              const newGuests = data.guestCasterIds.includes(caster.casterId)
                ? data.guestCasterIds.filter(id => id !== caster.casterId)
                : [...data.guestCasterIds, caster.casterId];
              onChange({ guestCasterIds: newGuests });
            }}
          />
        ))}
    </div>
  </div>
</div>
```

**CasterCard Sub-component**:
```tsx
interface CasterCardProps {
  caster: {
    casterId: number;
    name: string;
    avatarUrl?: string;
    voiceDescription: string;
  };
  selected: boolean;
  role: 'host' | 'guest';
  onToggle?: () => void;
}

function CasterCard({ caster, selected, role, onToggle }: CasterCardProps) {
  return (
    <Card
      className={cn(
        "cursor-pointer transition-all",
        selected && "ring-2 ring-purple-500"
      )}
      onClick={onToggle}
    >
      <CardContent className="p-4 flex flex-col items-center">
        <Avatar className="w-20 h-20">
          <AvatarImage src={caster.avatarUrl} alt={caster.name} />
          <AvatarFallback>{caster.name.charAt(0)}</AvatarFallback>
        </Avatar>

        <h4 className="font-semibold mt-3">{caster.name}</h4>
        <p className="text-sm text-gray-600 text-center mt-1">
          {caster.voiceDescription}
        </p>

        {selected && (
          <Badge variant="secondary" className="mt-2">
            {role === 'host' ? 'Host' : 'Guest'}
          </Badge>
        )}
      </CardContent>
    </Card>
  );
}
```

**Validation**:
- Host Caster: Required (exactly 1)
- Guest Casters: Optional (0-3 recommended for audio quality)

---

### 6. Step4ContentAreas.tsx

**Purpose**: Select 1-5 content areas that define the podcast's topic focus.

**Props**:
```typescript
interface Step4ContentAreasProps {
  data: Pick<WizardState['formData'], 'contentAreaIds'>;
  errors: Record<string, string>;
  onChange: (updates: Partial<WizardState['formData']>) => void;
}
```

**Data Fetching**:
```typescript
const { data: contentAreas, isLoading } = useContentAreas();
// Returns: Array of { contentAreaId, name, slug, description, iconName }
```

**Fields**:
```tsx
<div className="space-y-6" data-testid="wizard-step-4">
  <h2 className="text-2xl font-bold">Content Areas</h2>
  <p className="text-gray-600">
    Select 1-5 content areas for your podcast. PodForger will automatically find relevant news sources.
  </p>

  <div className="text-sm text-gray-600">
    Selected: {data.contentAreaIds.length}/5
  </div>

  {isLoading ? (
    <SkeletonContentAreaCards count={6} />
  ) : (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {contentAreas.map(area => (
        <ContentAreaCard
          key={area.contentAreaId}
          contentArea={area}
          selected={data.contentAreaIds.includes(area.contentAreaId)}
          disabled={
            data.contentAreaIds.length >= 5 &&
            !data.contentAreaIds.includes(area.contentAreaId)
          }
          onToggle={() => {
            const newAreas = data.contentAreaIds.includes(area.contentAreaId)
              ? data.contentAreaIds.filter(id => id !== area.contentAreaId)
              : [...data.contentAreaIds, area.contentAreaId];
            onChange({ contentAreaIds: newAreas });
          }}
        />
      ))}
    </div>
  )}

  {errors.contentAreaIds && (
    <ErrorMessage>{errors.contentAreaIds}</ErrorMessage>
  )}
</div>
```

**ContentAreaCard Sub-component**:
```tsx
interface ContentAreaCardProps {
  contentArea: {
    contentAreaId: number;
    name: string;
    description: string;
    iconName?: string;
  };
  selected: boolean;
  disabled: boolean;
  onToggle: () => void;
}

function ContentAreaCard({ contentArea, selected, disabled, onToggle }: ContentAreaCardProps) {
  const Icon = getIconByName(contentArea.iconName); // Helper function

  return (
    <Card
      className={cn(
        "cursor-pointer transition-all",
        selected && "ring-2 ring-purple-500",
        disabled && "opacity-50 cursor-not-allowed"
      )}
      onClick={disabled ? undefined : onToggle}
      data-testid="content-area-card"
    >
      <CardContent className="p-4">
        <div className="flex items-center gap-3 mb-2">
          {Icon && <Icon className="w-6 h-6 text-purple-600" />}
          <h4 className="font-semibold">{contentArea.name}</h4>
        </div>

        <p className="text-sm text-gray-600">
          {contentArea.description}
        </p>

        {selected && (
          <div className="mt-3 flex items-center gap-2 text-sm text-purple-600">
            <Check className="w-4 h-4" />
            Selected
          </div>
        )}
      </CardContent>
    </Card>
  );
}
```

**Icon Mapping**:
```typescript
const ICON_MAP: Record<string, React.ComponentType<any>> = {
  'tech': Laptop,
  'gardening': Flower,
  'home': Home,
  'finance': DollarSign,
  'health': Heart,
  // ... more icons
};

function getIconByName(iconName?: string) {
  if (!iconName) return Mic; // Default icon
  return ICON_MAP[iconName] || Mic;
}
```

**Validation**:
- Content Areas: Required, must select 1-5 areas
- Error if 0 selected: "Please select at least one content area"
- Error if > 5 selected: "Maximum 5 content areas allowed"

---

### 7. Step5Review.tsx

**Purpose**: Display summary of all wizard steps with option to edit any section and final submission.

**Props**:
```typescript
interface Step5ReviewProps {
  data: WizardState['formData'];
  onEditStep: (step: number) => void;
  onSubmit: (isDraft: boolean) => Promise<void>;
  isSubmitting: boolean;
}
```

**Layout**:
```tsx
<div className="space-y-6" data-testid="wizard-step-5">
  <h2 className="text-2xl font-bold">Review & Confirm</h2>
  <p className="text-gray-600">Review your podcast configuration</p>

  {/* Basic Info Summary */}
  <Card>
    <CardHeader className="flex justify-between items-center">
      <h3 className="text-lg font-semibold">Basic Information</h3>
      <Button variant="ghost" size="sm" onClick={() => onEditStep(1)}>
        Edit
      </Button>
    </CardHeader>
    <CardContent>
      <div className="flex gap-4">
        {data.coverImagePreview ? (
          <img
            src={data.coverImagePreview}
            alt="Cover"
            className="w-24 h-24 rounded object-cover"
          />
        ) : (
          <div className="w-24 h-24 bg-gray-200 rounded flex items-center justify-center">
            <Mic className="w-12 h-12 text-gray-400" />
          </div>
        )}

        <div>
          <h4 className="font-semibold">{data.title}</h4>
          <p className="text-sm text-gray-600 mt-1">{data.description}</p>
          <p className="text-sm text-gray-500 mt-2">
            Language: {LANGUAGE_NAMES[data.language]}
          </p>
        </div>
      </div>
    </CardContent>
  </Card>

  {/* Episode Configuration Summary */}
  <Card>
    <CardHeader className="flex justify-between items-center">
      <h3 className="text-lg font-semibold">Episode Configuration</h3>
      <Button variant="ghost" size="sm" onClick={() => onEditStep(2)}>
        Edit
      </Button>
    </CardHeader>
    <CardContent>
      <div className="grid grid-cols-2 gap-4">
        <div>
          <Label className="text-gray-500">Target Duration</Label>
          <p>{data.targetDurationMinutes} minutes</p>
        </div>

        <div>
          <Label className="text-gray-500">Frequency</Label>
          <p className="capitalize">{data.episodeFrequency}</p>
          {data.publicationSchedule && (
            <p className="text-sm text-gray-600">
              {data.episodeFrequency === 'weekly' && DAY_NAMES[data.publicationSchedule.dayOfWeek!]}{' '}
              at {data.publicationSchedule.timeOfDay}
            </p>
          )}
        </div>

        <div className="col-span-2">
          <Label className="text-gray-500">Segments</Label>
          <div className="flex gap-2 mt-1">
            {data.segmentMix.includeIntro && <Badge>Intro</Badge>}
            {data.segmentMix.includeNews && <Badge>News</Badge>}
            {data.segmentMix.includeTopics && <Badge>Topics</Badge>}
            {data.segmentMix.includeOutro && <Badge>Outro</Badge>}
          </div>
        </div>
      </div>
    </CardContent>
  </Card>

  {/* Casters Summary */}
  <Card>
    <CardHeader className="flex justify-between items-center">
      <h3 className="text-lg font-semibold">Casters</h3>
      <Button variant="ghost" size="sm" onClick={() => onEditStep(3)}>
        Edit
      </Button>
    </CardHeader>
    <CardContent>
      {/* Fetch and display host caster */}
      <div className="mb-3">
        <Label className="text-gray-500">Host</Label>
        <CasterDisplay casterId={data.hostCasterId} />
      </div>

      {data.guestCasterIds.length > 0 && (
        <div>
          <Label className="text-gray-500">Guests</Label>
          <div className="flex gap-2 mt-1">
            {data.guestCasterIds.map(id => (
              <CasterDisplay key={id} casterId={id} compact />
            ))}
          </div>
        </div>
      )}
    </CardContent>
  </Card>

  {/* Content Areas Summary */}
  <Card>
    <CardHeader className="flex justify-between items-center">
      <h3 className="text-lg font-semibold">Content Areas</h3>
      <Button variant="ghost" size="sm" onClick={() => onEditStep(4)}>
        Edit
      </Button>
    </CardHeader>
    <CardContent>
      <div className="flex flex-wrap gap-2">
        {/* Fetch and display content area names */}
        {data.contentAreaIds.map(id => (
          <ContentAreaBadge key={id} contentAreaId={id} />
        ))}
      </div>
    </CardContent>
  </Card>

  {/* Final Actions */}
  <div className="flex justify-end gap-3 pt-4">
    <Button
      variant="outline"
      onClick={() => onSubmit(true)}
      disabled={isSubmitting}
    >
      Save as Draft
    </Button>

    <Button
      onClick={() => onSubmit(false)}
      disabled={isSubmitting}
    >
      {isSubmitting ? (
        <>
          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
          Creating...
        </>
      ) : (
        'Create & Activate Podcast'
      )}
    </Button>
  </div>
</div>
```

**Helper Components**:
```tsx
// Fetches and displays caster by ID
function CasterDisplay({ casterId, compact = false }: { casterId: number; compact?: boolean }) {
  const { data: caster } = useCaster(casterId);

  if (!caster) return <Skeleton className="h-8 w-32" />;

  if (compact) {
    return (
      <Avatar>
        <AvatarImage src={caster.avatarUrl} />
        <AvatarFallback>{caster.name.charAt(0)}</AvatarFallback>
      </Avatar>
    );
  }

  return (
    <div className="flex items-center gap-2">
      <Avatar className="w-10 h-10">
        <AvatarImage src={caster.avatarUrl} />
        <AvatarFallback>{caster.name.charAt(0)}</AvatarFallback>
      </Avatar>
      <span>{caster.name}</span>
    </div>
  );
}

// Fetches and displays content area name as badge
function ContentAreaBadge({ contentAreaId }: { contentAreaId: number }) {
  const { data: contentArea } = useContentArea(contentAreaId);

  if (!contentArea) return <Skeleton className="h-6 w-24" />;

  return <Badge variant="secondary">{contentArea.name}</Badge>;
}
```

---

### 8. CoverImageUpload.tsx

**Purpose**: Handle podcast cover image upload with preview and validation.

**Props**:
```typescript
interface CoverImageUploadProps {
  preview?: string;
  onFileSelect: (file: File, previewUrl: string) => void;
  error?: string;
  className?: string;
}
```

**Implementation**:
```tsx
function CoverImageUpload({ preview, onFileSelect, error, className }: CoverImageUploadProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Validation
    const validTypes = ['image/jpeg', 'image/png', 'image/webp'];
    if (!validTypes.includes(file.type)) {
      toast.error('Please upload a JPG, PNG, or WebP image');
      return;
    }

    const maxSize = 5 * 1024 * 1024; // 5MB
    if (file.size > maxSize) {
      toast.error('Image must be less than 5MB');
      return;
    }

    // Create preview URL
    const previewUrl = URL.createObjectURL(file);
    onFileSelect(file, previewUrl);
  };

  const handleRemove = () => {
    if (preview) {
      URL.revokeObjectURL(preview);
    }
    onFileSelect(undefined as any, '');
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  return (
    <div className={cn("space-y-2", className)} data-testid="cover-image-upload">
      <Label>Podcast Cover Image (Optional)</Label>
      <p className="text-sm text-gray-500">
        Square image recommended (1400x1400 or larger). Max 5MB.
      </p>

      {preview ? (
        <div className="relative w-48 h-48">
          <img
            src={preview}
            alt="Cover preview"
            className="w-full h-full object-cover rounded-lg"
          />
          <Button
            variant="destructive"
            size="icon"
            className="absolute top-2 right-2"
            onClick={handleRemove}
          >
            <X className="w-4 h-4" />
          </Button>
        </div>
      ) : (
        <div
          className="w-48 h-48 border-2 border-dashed border-gray-300 rounded-lg flex flex-col items-center justify-center cursor-pointer hover:border-purple-500 transition-colors"
          onClick={() => fileInputRef.current?.click()}
        >
          <ImagePlus className="w-12 h-12 text-gray-400 mb-2" />
          <p className="text-sm text-gray-600">Click to upload</p>
        </div>
      )}

      <input
        ref={fileInputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        onChange={handleFileChange}
        className="hidden"
      />

      {error && <ErrorMessage>{error}</ErrorMessage>}
    </div>
  );
}
```

**File Upload Flow**:
1. User clicks upload area
2. File input opens
3. User selects image file
4. Validate file type (jpg/png/webp)
5. Validate file size (< 5MB)
6. Create preview URL with `URL.createObjectURL()`
7. Pass file and preview URL to parent component
8. On wizard submit, upload file to backend `/api/podcasts/upload-cover`
9. Backend returns permanent URL
10. Create podcast with `coverImageUrl`

**Cleanup**:
- Revoke object URL on component unmount
- Revoke object URL on file remove
- Prevent memory leaks

---

### 9. PodcastDetailHeader.tsx

**Purpose**: Display podcast header with cover image, title, status, and action buttons.

**Props**:
```typescript
interface PodcastDetailHeaderProps {
  podcast: {
    podcastId: number;
    title: string;
    description: string;
    coverImageUrl?: string;
    status: 'active' | 'archived';
  };
  onEdit: () => void;
  onToggleStatus: () => void;
  onDelete: () => void;
}
```

**Layout**:
```tsx
<div className="flex flex-col md:flex-row gap-6" data-testid="podcast-detail-header">
  {/* Cover Image */}
  <div className="w-48 h-48 flex-shrink-0">
    {podcast.coverImageUrl ? (
      <img
        src={podcast.coverImageUrl}
        alt={podcast.title}
        className="w-full h-full object-cover rounded-lg"
      />
    ) : (
      <div className="w-full h-full bg-gradient-to-br from-purple-500 to-pink-500 rounded-lg flex items-center justify-center">
        <Mic className="w-24 h-24 text-white opacity-50" />
      </div>
    )}
  </div>

  {/* Info & Actions */}
  <div className="flex-1">
    <div className="flex items-start justify-between">
      <div>
        <div className="flex items-center gap-3">
          <h1 className="text-3xl font-bold">{podcast.title}</h1>
          <StatusBadge status={podcast.status} />
        </div>

        <p className="text-gray-600 dark:text-gray-400 mt-2 max-w-2xl">
          {podcast.description}
        </p>
      </div>
    </div>

    {/* Action Buttons */}
    <div className="flex gap-3 mt-6">
      <Button onClick={onEdit}>
        <Edit className="w-4 h-4 mr-2" />
        Edit Podcast
      </Button>

      <Button variant="outline" onClick={() => router.push(`/episodes?podcast=${podcast.podcastId}`)}>
        <List className="w-4 h-4 mr-2" />
        View Episodes
      </Button>

      <Button
        variant={podcast.status === 'active' ? 'secondary' : 'default'}
        onClick={onToggleStatus}
      >
        {podcast.status === 'active' ? (
          <>
            <Archive className="w-4 h-4 mr-2" />
            Archive
          </>
        ) : (
          <>
            <Play className="w-4 h-4 mr-2" />
            Activate
          </>
        )}
      </Button>

      <Button variant="destructive" onClick={onDelete}>
        <Trash2 className="w-4 h-4 mr-2" />
        Delete
      </Button>
    </div>
  </div>
</div>
```

---

### 10. StatusBadge.tsx (Shared Component)

**Purpose**: Display podcast status (active/archived) as a badge.

**Props**:
```typescript
interface StatusBadgeProps {
  status: 'active' | 'archived';
  className?: string;
}
```

**Implementation**:
```tsx
const STATUS_CONFIG = {
  active: {
    label: 'Active',
    variant: 'success' as const,
    color: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
  },
  archived: {
    label: 'Archived',
    variant: 'secondary' as const,
    color: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-200',
  },
};

function StatusBadge({ status, className }: StatusBadgeProps) {
  const config = STATUS_CONFIG[status];

  return (
    <Badge
      variant={config.variant}
      className={cn(config.color, className)}
      data-testid="status-badge"
    >
      {config.label}
    </Badge>
  );
}
```

---

## State Management

### TanStack Query Hooks

#### `lib/hooks/usePodcasts.ts`

```typescript
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';

// Fetch all user's podcasts
export function usePodcasts(filters?: { status?: 'active' | 'archived' }) {
  return useQuery({
    queryKey: ['podcasts', filters],
    queryFn: async () => {
      const response = await apiClient.get('/podcasts', { params: filters });
      return response.data;
    },
  });
}

// Fetch single podcast with full details
export function usePodcast(podcastId: number) {
  return useQuery({
    queryKey: ['podcasts', podcastId],
    queryFn: async () => {
      const response = await apiClient.get(`/podcasts/${podcastId}`);
      return response.data;
    },
    enabled: !!podcastId,
  });
}

// Create new podcast
export function useCreatePodcast() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: CreatePodcastData) => {
      // Upload cover image first if provided
      let coverImageUrl: string | undefined;

      if (data.coverImageFile) {
        const formData = new FormData();
        formData.append('file', data.coverImageFile);

        const uploadResponse = await apiClient.post('/podcasts/upload-cover', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });

        coverImageUrl = uploadResponse.data.url;
      }

      // Create podcast with all data
      const podcastData = {
        title: data.title,
        description: data.description,
        language: data.language,
        coverImageUrl,
        targetDurationMinutes: data.targetDurationMinutes,
        segmentMix: data.segmentMix,
        episodeFrequency: data.episodeFrequency,
        publicationSchedule: data.publicationSchedule,
        hostCasterId: data.hostCasterId,
        guestCasterIds: data.guestCasterIds,
        contentAreaIds: data.contentAreaIds,
        status: data.isDraft ? 'draft' : 'active',
      };

      const response = await apiClient.post('/podcasts', podcastData);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['podcasts'] });
      toast.success('Podcast created successfully!');
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.message || 'Failed to create podcast');
    },
  });
}

// Update existing podcast
export function useUpdatePodcast(podcastId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: UpdatePodcastData) => {
      // Similar to create, handle cover image upload
      let coverImageUrl: string | undefined = data.currentCoverImageUrl;

      if (data.coverImageFile) {
        const formData = new FormData();
        formData.append('file', data.coverImageFile);

        const uploadResponse = await apiClient.post('/podcasts/upload-cover', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });

        coverImageUrl = uploadResponse.data.url;
      }

      const podcastData = {
        title: data.title,
        description: data.description,
        language: data.language,
        coverImageUrl,
        targetDurationMinutes: data.targetDurationMinutes,
        segmentMix: data.segmentMix,
        episodeFrequency: data.episodeFrequency,
        publicationSchedule: data.publicationSchedule,
        hostCasterId: data.hostCasterId,
        guestCasterIds: data.guestCasterIds,
        contentAreaIds: data.contentAreaIds,
      };

      const response = await apiClient.put(`/podcasts/${podcastId}`, podcastData);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['podcasts'] });
      queryClient.invalidateQueries({ queryKey: ['podcasts', podcastId] });
      toast.success('Podcast updated successfully!');
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.message || 'Failed to update podcast');
    },
  });
}

// Toggle podcast status (active ↔ archived)
export function useTogglePodcastStatus(podcastId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (newStatus: 'active' | 'archived') => {
      const response = await apiClient.patch(`/podcasts/${podcastId}/status`, {
        status: newStatus,
      });
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['podcasts'] });
      queryClient.invalidateQueries({ queryKey: ['podcasts', podcastId] });
      toast.success('Podcast status updated');
    },
  });
}

// Delete podcast
export function useDeletePodcast() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (podcastId: number) => {
      await apiClient.delete(`/podcasts/${podcastId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['podcasts'] });
      toast.success('Podcast deleted successfully');
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.message || 'Failed to delete podcast');
    },
  });
}
```

#### `lib/hooks/useContentAreas.ts`

```typescript
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';

// Fetch all active content areas
export function useContentAreas() {
  return useQuery({
    queryKey: ['content-areas'],
    queryFn: async () => {
      const response = await apiClient.get('/content-areas');
      return response.data;
    },
    staleTime: 1000 * 60 * 10, // Cache for 10 minutes (rarely changes)
  });
}

// Fetch single content area by ID
export function useContentArea(contentAreaId: number) {
  return useQuery({
    queryKey: ['content-areas', contentAreaId],
    queryFn: async () => {
      const response = await apiClient.get(`/content-areas/${contentAreaId}`);
      return response.data;
    },
    enabled: !!contentAreaId,
    staleTime: 1000 * 60 * 10,
  });
}
```

#### `lib/hooks/useCasters.ts`

```typescript
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';

// Fetch all available casters
export function useCasters() {
  return useQuery({
    queryKey: ['casters'],
    queryFn: async () => {
      const response = await apiClient.get('/casters');
      return response.data;
    },
    staleTime: 1000 * 60 * 5, // Cache for 5 minutes
  });
}

// Fetch single caster by ID
export function useCaster(casterId: number) {
  return useQuery({
    queryKey: ['casters', casterId],
    queryFn: async () => {
      const response = await apiClient.get(`/casters/${casterId}`);
      return response.data;
    },
    enabled: !!casterId,
    staleTime: 1000 * 60 * 5,
  });
}
```

---

## Form Validation

### Zod Schemas (`lib/validation/podcast-schemas.ts`)

```typescript
import { z } from 'zod';

// Step 1: Basic Info
export const basicInfoSchema = z.object({
  title: z.string()
    .min(3, 'Title must be at least 3 characters')
    .max(100, 'Title must be less than 100 characters'),
  description: z.string()
    .min(10, 'Description must be at least 10 characters')
    .max(500, 'Description must be less than 500 characters'),
  language: z.string().min(2, 'Please select a language'),
  coverImageFile: z.instanceof(File).optional(),
  coverImagePreview: z.string().optional(),
});

// Step 2: Episode Config
export const episodeConfigSchema = z.object({
  targetDurationMinutes: z.number()
    .min(10, 'Duration must be at least 10 minutes')
    .max(60, 'Duration must be at most 60 minutes'),
  segmentMix: z.object({
    includeIntro: z.boolean(),
    includeNews: z.boolean(),
    includeTopics: z.boolean(),
    includeOutro: z.boolean(),
  }).refine(
    (data) => Object.values(data).some(v => v === true),
    { message: 'At least one segment must be selected' }
  ),
  episodeFrequency: z.enum(['daily', 'weekly', 'manual']),
  publicationSchedule: z.object({
    dayOfWeek: z.number().min(0).max(6).optional(),
    timeOfDay: z.string().regex(/^\d{2}:\d{2}$/),
  }).optional(),
}).refine(
  (data) => {
    if (data.episodeFrequency === 'weekly' && !data.publicationSchedule?.dayOfWeek) {
      return false;
    }
    return true;
  },
  {
    message: 'Day of week is required for weekly frequency',
    path: ['publicationSchedule', 'dayOfWeek'],
  }
);

// Step 3: Casters
export const castersSchema = z.object({
  hostCasterId: z.number({
    required_error: 'Please select a host caster',
  }).positive(),
  guestCasterIds: z.array(z.number()).max(3, 'Maximum 3 guest casters allowed'),
});

// Step 4: Content Areas
export const contentAreasSchema = z.object({
  contentAreaIds: z.array(z.number())
    .min(1, 'Please select at least one content area')
    .max(5, 'Maximum 5 content areas allowed'),
});

// Complete wizard schema (all steps combined)
export const completePodcastSchema = basicInfoSchema
  .merge(episodeConfigSchema)
  .merge(castersSchema)
  .merge(contentAreasSchema);

// Type inference
export type BasicInfoFormData = z.infer<typeof basicInfoSchema>;
export type EpisodeConfigFormData = z.infer<typeof episodeConfigSchema>;
export type CastersFormData = z.infer<typeof castersSchema>;
export type ContentAreasFormData = z.infer<typeof contentAreasSchema>;
export type CompletePodcastFormData = z.infer<typeof completePodcastSchema>;
```

### Validation Functions

```typescript
// Validate individual wizard step
export function validateStep(
  step: number,
  formData: Partial<CompletePodcastFormData>
): { isValid: boolean; errors: Record<string, string> } {
  try {
    switch (step) {
      case 1:
        basicInfoSchema.parse(formData);
        break;
      case 2:
        episodeConfigSchema.parse(formData);
        break;
      case 3:
        castersSchema.parse(formData);
        break;
      case 4:
        contentAreasSchema.parse(formData);
        break;
      case 5:
        completePodcastSchema.parse(formData);
        break;
    }

    return { isValid: true, errors: {} };
  } catch (error) {
    if (error instanceof z.ZodError) {
      const errors: Record<string, string> = {};
      error.errors.forEach(err => {
        const path = err.path.join('.');
        errors[path] = err.message;
      });
      return { isValid: false, errors };
    }

    return { isValid: false, errors: { general: 'Validation failed' } };
  }
}
```

---

## Mock Data

### Mock Podcasts (`lib/mock-data/podcasts.ts`)

```typescript
export const MOCK_PODCASTS = [
  {
    podcastId: 1,
    userId: 1,
    title: "Tech News Daily",
    description: "Your daily dose of technology news and AI updates",
    language: "en",
    coverImageUrl: "/images/podcasts/tech-news-daily.jpg",
    status: "active" as const,
    targetDurationMinutes: 20,
    segmentMix: {
      includeIntro: true,
      includeNews: true,
      includeTopics: true,
      includeOutro: true,
    },
    episodeFrequency: "daily" as const,
    publicationSchedule: {
      timeOfDay: "09:00",
    },
    hostCasterId: 1,
    guestCasterIds: [2, 3],
    contentAreaIds: [1, 2], // Tech & AI, Finance
    episodeStats: {
      total: 45,
      published: 42,
      draft: 2,
      generating: 1,
    },
    createdAt: "2025-09-15T10:00:00Z",
    updatedAt: "2025-10-31T08:00:00Z",
  },
  {
    podcastId: 2,
    userId: 1,
    title: "Garden Guru Weekly",
    description: "Weekly gardening tips, plant care, and landscaping ideas",
    language: "en",
    coverImageUrl: "/images/podcasts/garden-guru.jpg",
    status: "active" as const,
    targetDurationMinutes: 30,
    segmentMix: {
      includeIntro: true,
      includeNews: false,
      includeTopics: true,
      includeOutro: true,
    },
    episodeFrequency: "weekly" as const,
    publicationSchedule: {
      dayOfWeek: 6, // Saturday
      timeOfDay: "08:00",
    },
    hostCasterId: 2,
    guestCasterIds: [],
    contentAreaIds: [3], // Gardening
    episodeStats: {
      total: 12,
      published: 10,
      draft: 1,
      generating: 1,
    },
    createdAt: "2025-08-01T14:00:00Z",
    updatedAt: "2025-10-28T07:00:00Z",
  },
  {
    podcastId: 3,
    userId: 1,
    title: "Home Improvement Hub",
    description: "DIY projects, renovation tips, and interior design inspiration",
    language: "en",
    status: "archived" as const,
    targetDurationMinutes: 45,
    segmentMix: {
      includeIntro: true,
      includeNews: true,
      includeTopics: true,
      includeOutro: false,
    },
    episodeFrequency: "manual" as const,
    hostCasterId: 1,
    guestCasterIds: [3],
    contentAreaIds: [4, 5], // Home Renovations, DIY
    episodeStats: {
      total: 8,
      published: 8,
      draft: 0,
      generating: 0,
    },
    createdAt: "2025-07-10T11:00:00Z",
    updatedAt: "2025-09-20T15:00:00Z",
    archivedAt: "2025-09-20T15:00:00Z",
  },
];

export const MOCK_CONTENT_AREAS = [
  {
    contentAreaId: 1,
    name: "Tech & AI",
    slug: "tech-ai",
    description: "Technology news, artificial intelligence, and software development",
    iconName: "tech",
    displayOrder: 1,
    isActive: true,
  },
  {
    contentAreaId: 2,
    name: "Finance & Investing",
    slug: "finance-investing",
    description: "Personal finance, stock market, and investment strategies",
    iconName: "finance",
    displayOrder: 2,
    isActive: true,
  },
  {
    contentAreaId: 3,
    name: "Gardening",
    slug: "gardening",
    description: "Gardening tips, plant care, and landscaping",
    iconName: "gardening",
    displayOrder: 3,
    isActive: true,
  },
  {
    contentAreaId: 4,
    name: "Home Renovations",
    slug: "home-renovations",
    description: "DIY home improvement, renovation projects, and interior design",
    iconName: "home",
    displayOrder: 4,
    isActive: true,
  },
  {
    contentAreaId: 5,
    name: "Health & Fitness",
    slug: "health-fitness",
    description: "Wellness, exercise, nutrition, and mental health",
    iconName: "health",
    displayOrder: 5,
    isActive: true,
  },
  {
    contentAreaId: 6,
    name: "Business & Entrepreneurship",
    slug: "business-entrepreneurship",
    description: "Startups, business strategies, and entrepreneurial insights",
    iconName: "business",
    displayOrder: 6,
    isActive: true,
  },
];

export function useMockPodcasts(filters?: { status?: 'active' | 'archived' }) {
  return useQuery({
    queryKey: ['podcasts', filters],
    queryFn: () => {
      let podcasts = [...MOCK_PODCASTS];

      if (filters?.status) {
        podcasts = podcasts.filter(p => p.status === filters.status);
      }

      return Promise.resolve(podcasts);
    },
  });
}

export function useMockContentAreas() {
  return useQuery({
    queryKey: ['content-areas'],
    queryFn: () => Promise.resolve(MOCK_CONTENT_AREAS),
  });
}
```

---

## Test Specifications

### Playwright E2E Tests (28 total tests)

**Test File 1**: `tests/e2e/podcasts-list.spec.ts` (8 tests)

```typescript
import { test, expect } from '@playwright/test';

test.describe('Podcast List Page', () => {
  test.beforeEach(async ({ page }) => {
    // Login as test user
    await page.goto('/login');
    await page.fill('[name="email"]', 'test@example.com');
    await page.fill('[name="password"]', 'password123');
    await page.click('button[type="submit"]');
    await page.waitForURL('/dashboard');

    // Navigate to podcasts page
    await page.goto('/podcasts');
  });

  test('should display podcast list page header', async ({ page }) => {
    await expect(page.locator('h1')).toHaveText('My Podcasts');
    await expect(page.locator('[data-testid="create-podcast-button"]')).toBeVisible();
  });

  test('should display podcasts in card grid', async ({ page }) => {
    const grid = page.locator('[data-testid="podcast-grid"]');
    await expect(grid).toBeVisible();

    const cards = page.locator('[data-testid="podcast-card"]');
    await expect(cards).toHaveCount(3); // Based on mock data
  });

  test('should filter podcasts by status', async ({ page }) => {
    // Default: All
    await expect(page.locator('[data-testid="podcast-card"]')).toHaveCount(3);

    // Filter: Active
    await page.click('button:has-text("Active")');
    await expect(page.locator('[data-testid="podcast-card"]')).toHaveCount(2);

    // Filter: Archived
    await page.click('button:has-text("Archived")');
    await expect(page.locator('[data-testid="podcast-card"]')).toHaveCount(1);
  });

  test('should navigate to podcast detail on card click', async ({ page }) => {
    await page.click('[data-testid="podcast-card"]').first();
    await page.waitForURL(/\/podcasts\/\d+/);
    await expect(page.locator('[data-testid="podcast-detail-header"]')).toBeVisible();
  });

  test('should show empty state when no podcasts', async ({ page }) => {
    // Mock empty response (requires test API)
    await page.route('**/api/podcasts*', route => {
      route.fulfill({ json: [] });
    });

    await page.reload();

    await expect(page.locator('[data-testid="no-podcasts-empty-state"]')).toBeVisible();
    await expect(page.locator('text=Create your first podcast')).toBeVisible();
  });

  test('should navigate to create wizard from empty state', async ({ page }) => {
    // Setup empty state
    await page.route('**/api/podcasts*', route => {
      route.fulfill({ json: [] });
    });
    await page.reload();

    await page.click('button:has-text("Create Your First Podcast")');
    await page.waitForURL('/podcasts/new');
    await expect(page.locator('[data-testid="create-podcast-wizard"]')).toBeVisible();
  });

  test('should show loading state', async ({ page }) => {
    // Delay API response
    await page.route('**/api/podcasts*', async route => {
      await new Promise(resolve => setTimeout(resolve, 1000));
      route.continue();
    });

    await page.goto('/podcasts');

    // Check for skeleton cards during loading
    await expect(page.locator('[data-testid="skeleton-podcast-card"]')).toBeVisible();
  });

  test('should display podcast status badges', async ({ page }) => {
    const archivedCard = page.locator('[data-testid="podcast-card"]').filter({ hasText: 'Home Improvement Hub' });
    await expect(archivedCard.locator('[data-testid="status-badge"]:has-text("Archived")')).toBeVisible();

    const activeCard = page.locator('[data-testid="podcast-card"]').filter({ hasText: 'Tech News Daily' });
    await expect(activeCard.locator('[data-testid="status-badge"]')).not.toBeVisible(); // Active badges not shown on list
  });
});
```

**Test File 2**: `tests/e2e/podcast-wizard-step1.spec.ts` (5 tests)

```typescript
test.describe('Create Podcast Wizard - Step 1 (Basic Info)', () => {
  test.beforeEach(async ({ page }) => {
    await loginAsTestUser(page);
    await page.goto('/podcasts/new');
  });

  test('should display step 1 form fields', async ({ page }) => {
    await expect(page.locator('h2:has-text("Basic Information")')).toBeVisible();
    await expect(page.locator('[id="title"]')).toBeVisible();
    await expect(page.locator('[id="description"]')).toBeVisible();
    await expect(page.locator('[id="language"]')).toBeVisible();
    await expect(page.locator('[data-testid="cover-image-upload"]')).toBeVisible();
  });

  test('should validate required fields', async ({ page }) => {
    // Try to proceed without filling required fields
    await page.click('button:has-text("Next")');

    await expect(page.locator('text=Title must be at least 3 characters')).toBeVisible();
    await expect(page.locator('text=Description must be at least 10 characters')).toBeVisible();
    await expect(page.locator('text=Please select a language')).toBeVisible();
  });

  test('should validate title length', async ({ page }) => {
    await page.fill('[id="title"]', 'ab'); // 2 characters
    await page.click('button:has-text("Next")');
    await expect(page.locator('text=Title must be at least 3 characters')).toBeVisible();

    await page.fill('[id="title"]', 'a'.repeat(101)); // 101 characters
    await page.click('button:has-text("Next")');
    await expect(page.locator('text=Title must be less than 100 characters')).toBeVisible();
  });

  test('should show character count for description', async ({ page }) => {
    await page.fill('[id="description"]', 'This is a test description');
    await expect(page.locator('text=26/500 characters')).toBeVisible();
  });

  test('should proceed to step 2 with valid data', async ({ page }) => {
    await page.fill('[id="title"]', 'My Test Podcast');
    await page.fill('[id="description"]', 'A wonderful test podcast description');
    await page.selectOption('[id="language"]', 'en');

    await page.click('button:has-text("Next")');

    await expect(page.locator('h2:has-text("Episode Configuration")')).toBeVisible();
    await expect(page.locator('[data-testid="wizard-progress"]')).toContainText('Step 2 of 5');
  });
});
```

**Test File 3**: `tests/e2e/podcast-wizard-complete.spec.ts` (8 tests)

```typescript
test.describe('Create Podcast Wizard - Complete Flow', () => {
  test.beforeEach(async ({ page }) => {
    await loginAsTestUser(page);
    await page.goto('/podcasts/new');
  });

  test('should complete full wizard and create podcast', async ({ page }) => {
    // Step 1: Basic Info
    await page.fill('[id="title"]', 'Complete Test Podcast');
    await page.fill('[id="description"]', 'Testing the complete wizard flow');
    await page.selectOption('[id="language"]', 'en');
    await page.click('button:has-text("Next")');

    // Step 2: Episode Config
    await page.selectOption('[id="duration"]', '20');
    await page.check('[id="include-intro"]');
    await page.check('[id="include-news"]');
    await page.check('[id="include-topics"]');
    await page.click('input[value="weekly"]');
    await page.selectOption('select[name="dayOfWeek"]', '1'); // Monday
    await page.click('button:has-text("Next")');

    // Step 3: Casters
    await page.click('[data-testid="caster-card"]').first(); // Select host
    await page.click('button:has-text("Next")');

    // Step 4: Content Areas
    await page.click('[data-testid="content-area-card"]').first();
    await page.click('[data-testid="content-area-card"]').nth(1);
    await page.click('button:has-text("Next")');

    // Step 5: Review & Create
    await expect(page.locator('h2:has-text("Review & Confirm")')).toBeVisible();
    await expect(page.locator('text=Complete Test Podcast')).toBeVisible();

    await page.click('button:has-text("Create & Activate Podcast")');

    // Should redirect to podcast list
    await page.waitForURL('/podcasts');
    await expect(page.locator('text=Podcast created successfully')).toBeVisible();
  });

  test('should save podcast as draft', async ({ page }) => {
    // Fill Step 1
    await page.fill('[id="title"]', 'Draft Podcast');
    await page.fill('[id="description"]', 'This is a draft podcast');
    await page.selectOption('[id="language"]', 'en');

    // Save as draft
    await page.click('button:has-text("Save Draft")');

    await page.waitForURL('/podcasts');
    await expect(page.locator('text=Draft saved successfully')).toBeVisible();
  });

  test('should allow editing previous steps', async ({ page }) => {
    // Complete steps 1-3
    await fillStep1(page, { title: 'Test', description: 'Description', language: 'en' });
    await fillStep2(page);
    await fillStep3(page);
    await page.click('button:has-text("Next")'); // Go to step 4

    // Go back to step 2
    await page.click('button:has-text("Back")'); // Back to step 3
    await page.click('button:has-text("Back")'); // Back to step 2

    await expect(page.locator('h2:has-text("Episode Configuration")')).toBeVisible();

    // Change duration
    await page.selectOption('[id="duration"]', '30');

    // Proceed forward
    await page.click('button:has-text("Next")');
    await page.click('button:has-text("Next")');
    await page.click('button:has-text("Next")');

    // Review should show updated duration
    await expect(page.locator('text=30 minutes')).toBeVisible();
  });

  test('should enforce content area limits (1-5)', async ({ page }) => {
    // Navigate to step 4
    await fillStepsUntil(page, 4);

    // Try to select 6 content areas
    for (let i = 0; i < 6; i++) {
      await page.click(`[data-testid="content-area-card"]`).nth(i);
    }

    // 6th card should be disabled
    const sixthCard = page.locator('[data-testid="content-area-card"]').nth(5);
    await expect(sixthCard).toHaveClass(/opacity-50/);

    // Try to proceed with 0 selections
    await page.click('[data-testid="content-area-card"]').first(); // Deselect
    await page.click('button:has-text("Next")');
    await expect(page.locator('text=Please select at least one content area')).toBeVisible();
  });

  test('should show progress indicator correctly', async ({ page }) => {
    await expect(page.locator('[data-testid="wizard-progress"]')).toContainText('Step 1 of 5');

    await fillStep1(page);
    await expect(page.locator('[data-testid="wizard-progress"]')).toContainText('Step 2 of 5');

    await fillStep2(page);
    await expect(page.locator('[data-testid="wizard-progress"]')).toContainText('Step 3 of 5');
  });

  test('should persist form data when navigating between steps', async ({ page }) => {
    const title = 'Persistence Test Podcast';

    // Fill step 1
    await page.fill('[id="title"]', title);
    await page.fill('[id="description"]', 'Testing persistence');
    await page.selectOption('[id="language"]', 'en');
    await page.click('button:has-text("Next")');

    // Go to step 3
    await fillStep2(page);
    await page.click('[data-testid="caster-card"]').first();
    await page.click('button:has-text("Next")');

    // Go back to step 1
    await page.click('button:has-text("Back")');
    await page.click('button:has-text("Back")');
    await page.click('button:has-text("Back")');

    // Title should still be filled
    await expect(page.locator('[id="title"]')).toHaveValue(title);
  });

  test('should show confirmation dialog on cancel', async ({ page }) => {
    await page.fill('[id="title"]', 'Test');

    page.on('dialog', dialog => {
      expect(dialog.message()).toContain('Are you sure');
      dialog.accept();
    });

    await page.click('button:has-text("Cancel")');
    await page.waitForURL('/podcasts');
  });

  test('should validate segment mix (at least one required)', async ({ page }) => {
    await fillStep1(page);

    // Uncheck all segments
    await page.uncheck('[id="include-intro"]');
    await page.uncheck('[id="include-news"]');
    await page.uncheck('[id="include-topics"]');
    await page.uncheck('[id="include-outro"]');

    await page.click('button:has-text("Next")');
    await expect(page.locator('text=At least one segment must be selected')).toBeVisible();
  });
});
```

**Test File 4**: `tests/e2e/podcast-detail.spec.ts` (7 tests)

```typescript
test.describe('Podcast Detail Page', () => {
  test.beforeEach(async ({ page }) => {
    await loginAsTestUser(page);
    await page.goto('/podcasts/1'); // Tech News Daily
  });

  test('should display podcast detail header', async ({ page }) => {
    await expect(page.locator('[data-testid="podcast-detail-header"]')).toBeVisible();
    await expect(page.locator('h1:has-text("Tech News Daily")')).toBeVisible();
    await expect(page.locator('[data-testid="status-badge"]:has-text("Active")')).toBeVisible();
  });

  test('should display podcast metadata', async ({ page }) => {
    await expect(page.locator('text=Language: English')).toBeVisible();
    await expect(page.locator('text=Created')).toBeVisible();
  });

  test('should display episode statistics', async ({ page }) => {
    const statsCard = page.locator('[data-testid="podcast-stats"]');
    await expect(statsCard).toBeVisible();
    await expect(statsCard.locator('text=45')).toBeVisible(); // Total episodes
    await expect(statsCard.locator('text=42')).toBeVisible(); // Published
  });

  test('should navigate to edit wizard', async ({ page }) => {
    await page.click('button:has-text("Edit Podcast")');
    await page.waitForURL('/podcasts/1/edit');
    await expect(page.locator('[data-testid="create-podcast-wizard"]')).toBeVisible();
  });

  test('should toggle podcast status with confirmation', async ({ page }) => {
    page.on('dialog', dialog => {
      expect(dialog.message()).toContain('stop automatic episode generation');
      dialog.accept();
    });

    await page.click('button:has-text("Archive")');

    await page.waitForTimeout(500); // Wait for mutation
    await expect(page.locator('[data-testid="status-badge"]:has-text("Archived")')).toBeVisible();
  });

  test('should delete podcast with confirmation', async ({ page }) => {
    page.on('dialog', dialog => {
      expect(dialog.message()).toContain('permanently delete');
      dialog.accept();
    });

    await page.click('button:has-text("Delete")');

    await page.waitForURL('/podcasts');
    await expect(page.locator('text=Podcast deleted successfully')).toBeVisible();
  });

  test('should display content areas as tags', async ({ page }) => {
    await expect(page.locator('[data-testid="content-area-tags"]')).toBeVisible();
    await expect(page.locator('text=Tech & AI')).toBeVisible();
    await expect(page.locator('text=Finance & Investing')).toBeVisible();
  });
});
```

---

## Accessibility Requirements

### WCAG 2.1 AA Compliance

**Keyboard Navigation**:
- All interactive elements (cards, buttons, form fields) must be keyboard accessible
- Tab order follows logical visual flow
- Focus indicators visible (2px outline, high contrast)
- Enter/Space activates buttons and selects options
- Escape closes dialogs and cancels wizard

**Screen Reader Support**:
- `aria-label` on all icon-only buttons
- `aria-describedby` for form field error messages
- `role="region"` with `aria-label` for major page sections
- `aria-current="step"` for wizard progress indicator
- `aria-live="polite"` for toast notifications

**Color Contrast**:
- Text: ≥4.5:1 (normal), ≥3:1 (large text)
- Interactive elements: ≥3:1
- Status badges: ≥3:1 for background/text
- Dark mode: Same contrast requirements

**Form Accessibility**:
- `<label>` associated with all form inputs
- Required fields marked visually (`*`) and with `aria-required="true"`
- Error messages announced to screen readers
- Error summary at top of form for screen readers
- Autocomplete attributes for known fields (name, email)

**Image Accessibility**:
- Podcast cover images have descriptive `alt` text
- Decorative icons have `aria-hidden="true"`
- Focus indicators on image upload areas

---

## Implementation Checklist

### Phase 1: Setup & Data Model (3 days)

- [ ] Create database migration for `content_areas` table
- [ ] Create database migration for `podcast_content_areas` junction table
- [ ] Create database migration for `content_area_rss_sources` junction table
- [ ] Update `podcasts` table with `cover_image_url` and `status` columns
- [ ] Seed database with initial content areas (Tech & AI, Gardening, etc.)
- [ ] Create API endpoint: `GET /api/content-areas` (list active areas)
- [ ] Create API endpoint: `POST /api/podcasts/upload-cover` (image upload)

### Phase 2: Podcast List Page (2 days)

- [ ] Implement `PodcastCard` component
- [ ] Implement `PodcastGrid` component with responsive layout
- [ ] Implement `NoPodcastsEmptyState` component
- [ ] Implement `StatusBadge` shared component
- [ ] Implement status filter tabs (All/Active/Archived)
- [ ] Create `/podcasts` page with data fetching
- [ ] Create `usePodcasts()` TanStack Query hook
- [ ] Write 8 Playwright tests for podcast list page

### Phase 3: Create Wizard - Steps 1-2 (3 days)

- [ ] Implement `CreatePodcastWizard` orchestrator component
- [ ] Implement `WizardProgress` component
- [ ] Implement `Step1BasicInfo` with form fields
- [ ] Implement `CoverImageUpload` component with preview
- [ ] Implement `Step2EpisodeConfig` with all configuration options
- [ ] Create Zod validation schemas for steps 1-2
- [ ] Implement wizard navigation (Next/Back/Cancel)
- [ ] Create `/podcasts/new` page
- [ ] Write 5 Playwright tests for Step 1

### Phase 4: Create Wizard - Steps 3-5 (4 days)

- [ ] Implement `Step3Casters` with caster selection
- [ ] Implement `CasterCard` sub-component
- [ ] Implement `Step4ContentAreas` with 1-5 selection limit
- [ ] Implement `ContentAreaCard` sub-component with icons
- [ ] Implement `Step5Review` with all summaries
- [ ] Implement "Edit" buttons to jump back to specific steps
- [ ] Create Zod validation schemas for steps 3-5
- [ ] Implement "Save Draft" functionality
- [ ] Implement final submission (Create & Activate)
- [ ] Create `useCreatePodcast()` mutation hook
- [ ] Create `useContentAreas()` and `useCasters()` hooks
- [ ] Write 8 Playwright tests for complete wizard flow

### Phase 5: Podcast Detail Page (2 days)

- [ ] Implement `PodcastDetailHeader` component
- [ ] Implement `PodcastStats` component
- [ ] Implement content area tags display
- [ ] Implement caster list display
- [ ] Create `/podcasts/[id]` page with data fetching
- [ ] Create `usePodcast(id)` hook for detail fetching
- [ ] Implement toggle status mutation
- [ ] Implement delete podcast mutation
- [ ] Write 7 Playwright tests for detail page

### Phase 6: Edit Functionality (2 days)

- [ ] Create `/podcasts/[id]/edit` page
- [ ] Pre-fill wizard with existing podcast data
- [ ] Implement `useUpdatePodcast(id)` mutation hook
- [ ] Handle cover image update (keep existing or upload new)
- [ ] Update wizard submit to call update endpoint instead of create
- [ ] Write tests for edit flow

### Phase 7: Testing & Polish (2 days)

- [ ] Run all 28 Playwright tests, ensure 100% pass rate
- [ ] TypeScript compilation: 0 errors
- [ ] ESLint: 0 errors
- [ ] Accessibility audit with axe DevTools
- [ ] Cross-browser testing (Chrome, Firefox, Safari)
- [ ] Mobile responsiveness verification (375px, 768px, 1024px)
- [ ] Dark mode verification
- [ ] Performance optimization (lazy loading, code splitting)

**Total Estimated Time**: 18-20 days (3-4 weeks)

---

## Notes

### Future Enhancements (Deferred)

- **Podcast Analytics**: View detailed episode performance metrics
- **Bulk Actions**: Archive/delete multiple podcasts at once
- **Podcast Templates**: Save common configurations as templates
- **Import/Export**: Export podcast configuration as JSON
- **Podcast Collaboration**: Share podcast with other users
- **Custom Caster Creation**: Allow users to create their own casters (currently admin-only)
- **Custom RSS Sources**: Allow users to add custom RSS feeds (currently content-area-based)
- **Advanced Scheduling**: Complex scheduling rules (first Monday, last Friday, etc.)

### Known Limitations

- Maximum 5 content areas per podcast (reasonable constraint to prevent too broad focus)
- Maximum 3 guest casters (audio quality consideration)
- Cover images must be square (podcast standard)
- Episode frequency limited to daily/weekly/manual (complex schedules deferred)

---

**END OF DD-F004 DESIGN DOCUMENT**
