# AI Agent Prompt: Implement Audio API Frontend Service

**Contract**: `api-contracts/v1/audio-api.yaml`
**Generated Types**: `frontend/src/types/api/audio.generated.ts`
**Task**: Create audio service from scratch using contract-first approach
**Standard**: OpenAPI contract uses camelCase, frontend must match

---

## Objective

**GREENFIELD IMPLEMENTATION**: The Audio API has NO existing frontend implementation. This is the ideal contract-first scenario - implement the audio service from scratch using auto-generated types.

**Key Requirements**:
- ✅ Import and use generated types from `@/types/api/audio.generated`
- ✅ Use camelCase field names matching the contract
- ✅ Implement all 4 API endpoints
- ✅ Add polling mechanism for status updates
- ✅ Include proper error handling
- ✅ Create React components for audio controls
- ✅ TypeScript strict mode compliance

---

## Generated Types Location

After running the type generation script, types are available at:
```typescript
import {
  GenerateSegmentAudioResponse,
  GenerateEpisodeAudioResponse,
  ConcatenateEpisodeRequest,
  ConcatenateEpisodeResponse,
  SegmentAudioStatus,
  EpisodeAudioStatusResponse,
  ErrorResponse
} from '@/types/api/audio.generated';
```

---

## API Endpoints to Implement

| Method | Path | Purpose | Request Body | Response Type |
|--------|------|---------|--------------|---------------|
| POST | `/api/v1/audio/segments/{segmentId}/generate` | Generate audio for single segment | Empty | GenerateSegmentAudioResponse |
| POST | `/api/v1/audio/episodes/{episodeId}/generate` | Generate audio for all episode segments | Empty | GenerateEpisodeAudioResponse |
| POST | `/api/v1/audio/episodes/{episodeId}/concatenate` | Concatenate episode segments | ConcatenateEpisodeRequest | ConcatenateEpisodeResponse |
| GET | `/api/v1/audio/episodes/{episodeId}/status` | Get audio generation status | N/A | EpisodeAudioStatusResponse |

**Total Endpoints**: 4

---

## File 1: Create Audio Service

**Create**: `frontend/src/services/audioService.ts`

**Full Implementation**:
```typescript
import {
  GenerateSegmentAudioResponse,
  GenerateEpisodeAudioResponse,
  ConcatenateEpisodeRequest,
  ConcatenateEpisodeResponse,
  EpisodeAudioStatusResponse,
  ErrorResponse
} from '@/types/api/audio.generated';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

class AudioService {
  /**
   * Get authentication headers
   */
  private getAuthHeaders(): HeadersInit {
    const token = localStorage.getItem('token');
    return {
      'Content-Type': 'application/json',
      ...(token && { Authorization: `Bearer ${token}` }),
    };
  }

  /**
   * Handle API errors
   */
  private async handleError(response: Response): Promise<never> {
    const error: ErrorResponse = await response.json();
    throw new Error(error.detail);
  }

  /**
   * Generate audio for a single segment
   * POST /api/v1/audio/segments/{segmentId}/generate
   */
  async generateSegmentAudio(segmentId: number): Promise<GenerateSegmentAudioResponse> {
    const response = await fetch(
      `${API_BASE}/audio/segments/${segmentId}/generate`,
      {
        method: 'POST',
        headers: this.getAuthHeaders(),
      }
    );

    if (!response.ok) {
      return this.handleError(response);
    }

    return response.json();
  }

  /**
   * Generate audio for all episode segments
   * POST /api/v1/audio/episodes/{episodeId}/generate
   */
  async generateEpisodeAudio(episodeId: number): Promise<GenerateEpisodeAudioResponse> {
    const response = await fetch(
      `${API_BASE}/audio/episodes/${episodeId}/generate`,
      {
        method: 'POST',
        headers: this.getAuthHeaders(),
      }
    );

    if (!response.ok) {
      return this.handleError(response);
    }

    return response.json();
  }

  /**
   * Concatenate episode segments into final audio
   * POST /api/v1/audio/episodes/{episodeId}/concatenate
   */
  async concatenateEpisode(
    episodeId: number,
    request: ConcatenateEpisodeRequest = {}
  ): Promise<ConcatenateEpisodeResponse> {
    const response = await fetch(
      `${API_BASE}/audio/episodes/${episodeId}/concatenate`,
      {
        method: 'POST',
        headers: this.getAuthHeaders(),
        body: JSON.stringify(request),
      }
    );

    if (!response.ok) {
      return this.handleError(response);
    }

    return response.json();
  }

  /**
   * Get episode audio generation status
   * GET /api/v1/audio/episodes/{episodeId}/status
   */
  async getEpisodeAudioStatus(episodeId: number): Promise<EpisodeAudioStatusResponse> {
    const response = await fetch(
      `${API_BASE}/audio/episodes/${episodeId}/status`,
      {
        method: 'GET',
        headers: this.getAuthHeaders(),
      }
    );

    if (!response.ok) {
      return this.handleError(response);
    }

    return response.json();
  }

  /**
   * Poll episode audio status until completion or failure
   * @param episodeId Episode ID
   * @param interval Polling interval in ms (default 5000)
   * @param timeout Max polling time in ms (default 30 minutes)
   * @param onProgress Optional callback for progress updates
   * @returns Promise that resolves when episode audio is complete
   */
  async pollUntilComplete(
    episodeId: number,
    interval: number = 5000,
    timeout: number = 30 * 60 * 1000,
    onProgress?: (status: EpisodeAudioStatusResponse) => void
  ): Promise<EpisodeAudioStatusResponse> {
    const startTime = Date.now();

    while (Date.now() - startTime < timeout) {
      const status = await this.getEpisodeAudioStatus(episodeId);

      // Call progress callback if provided
      if (onProgress) {
        onProgress(status);
      }

      // Check terminal states
      if (status.status === 'completed') {
        return status;
      }

      if (status.status === 'failed') {
        throw new Error('Episode audio generation failed');
      }

      // Wait before next poll
      await new Promise(resolve => setTimeout(resolve, interval));
    }

    throw new Error('Episode audio generation timeout');
  }

  /**
   * Get estimated completion percentage based on segment status
   */
  getCompletionPercentage(status: EpisodeAudioStatusResponse): number {
    if (status.segments.length === 0) return 0;

    const completedSegments = status.segments.filter(
      seg => seg.status === 'completed'
    ).length;

    return Math.round((completedSegments / status.segments.length) * 100);
  }
}

export const audioService = new AudioService();
```

**Features Implemented**:
- ✅ All 4 API endpoints
- ✅ Authentication via JWT token
- ✅ Error handling with type-safe ErrorResponse
- ✅ Polling mechanism with configurable interval/timeout
- ✅ Progress callback support
- ✅ Completion percentage calculation
- ✅ Full TypeScript type safety

---

## File 2: Create Audio Controls Component

**Create**: `frontend/src/admin/resources/episodes/components/AudioControls.tsx`

**Full Implementation**:
```typescript
import React, { useState } from 'react';
import { Button, CircularProgress, Box, Chip } from '@mui/material';
import { useNotify, useRefresh } from 'react-admin';
import MicIcon from '@mui/icons-material/Mic';
import MergeTypeIcon from '@mui/icons-material/MergeType';
import { audioService } from '@/services/audioService';
import type { EpisodeAudioStatusResponse } from '@/types/api/audio.generated';

interface AudioControlsProps {
  episodeId: number;
  currentStatus: string;
  onStatusUpdate?: (status: EpisodeAudioStatusResponse) => void;
}

export const AudioControls: React.FC<AudioControlsProps> = ({
  episodeId,
  currentStatus,
  onStatusUpdate,
}) => {
  const [loading, setLoading] = useState(false);
  const [polling, setPolling] = useState(false);
  const notify = useNotify();
  const refresh = useRefresh();

  const handleGenerateAudio = async () => {
    setLoading(true);
    try {
      const response = await audioService.generateEpisodeAudio(episodeId);
      notify(`Audio generation queued: ${response.jobId}`, { type: 'success' });

      // Start polling for status
      setPolling(true);
      setTimeout(() => pollStatus(), 3000);
    } catch (error) {
      notify(`Error: ${(error as Error).message}`, { type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const handleConcatenate = async () => {
    setLoading(true);
    try {
      const response = await audioService.concatenateEpisode(episodeId, {
        crossfadeMs: 500, // Default 500ms crossfade
      });
      notify(`Concatenation queued: ${response.jobId}`, { type: 'success' });

      // Start polling for status
      setPolling(true);
      setTimeout(() => pollStatus(), 3000);
    } catch (error) {
      notify(`Error: ${(error as Error).message}`, { type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const pollStatus = async () => {
    try {
      const status = await audioService.getEpisodeAudioStatus(episodeId);

      // Update parent component
      if (onStatusUpdate) {
        onStatusUpdate(status);
      }

      // Check terminal states
      if (status.status === 'completed') {
        notify('Audio generation completed!', { type: 'success' });
        setPolling(false);
        refresh(); // Refresh React-Admin view
      } else if (status.status === 'failed') {
        notify('Audio generation failed', { type: 'error' });
        setPolling(false);
        refresh();
      } else {
        // Continue polling
        setTimeout(() => pollStatus(), 5000);
      }
    } catch (error) {
      console.error('Polling error:', error);
      setPolling(false);
    }
  };

  // Determine button states based on episode status
  const canGenerateAudio = currentStatus === 'writing_script' || currentStatus === 'script_generation';
  const canConcatenate = currentStatus === 'processing_audio' || currentStatus === 'generating_audio';
  const isProcessing = currentStatus === 'generating_audio' || currentStatus === 'processing_audio' || currentStatus === 'concatenating_audio';

  return (
    <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
      <Button
        variant="contained"
        startIcon={loading || polling ? <CircularProgress size={20} /> : <MicIcon />}
        onClick={handleGenerateAudio}
        disabled={!canGenerateAudio || loading || polling}
        color="primary"
      >
        {polling ? 'Generating...' : 'Generate Audio'}
      </Button>

      <Button
        variant="contained"
        startIcon={loading || polling ? <CircularProgress size={20} /> : <MergeTypeIcon />}
        onClick={handleConcatenate}
        disabled={!canConcatenate || loading || polling}
        color="secondary"
      >
        {polling ? 'Concatenating...' : 'Concatenate Audio'}
      </Button>

      {isProcessing && (
        <Chip
          label="Audio Processing..."
          color="info"
          size="small"
        />
      )}
    </Box>
  );
};
```

**Features**:
- ✅ Generate audio button with status-based enabling
- ✅ Concatenate button with configurable crossfade
- ✅ Automatic polling after action
- ✅ Status notifications
- ✅ Loading indicators
- ✅ React-Admin integration (useNotify, useRefresh)

---

## File 3: Create Audio Status Panel

**Create**: `frontend/src/admin/resources/episodes/components/AudioStatusPanel.tsx`

**Full Implementation**:
```typescript
import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  LinearProgress,
  List,
  ListItem,
  ListItemText,
  Chip,
  Alert,
} from '@mui/material';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import ErrorIcon from '@mui/icons-material/Error';
import HourglassEmptyIcon from '@mui/icons-material/HourglassEmpty';
import { audioService } from '@/services/audioService';
import type { EpisodeAudioStatusResponse, SegmentAudioStatus } from '@/types/api/audio.generated';

interface AudioStatusPanelProps {
  episodeId: number;
  autoRefresh?: boolean;
  refreshInterval?: number;
}

export const AudioStatusPanel: React.FC<AudioStatusPanelProps> = ({
  episodeId,
  autoRefresh = false,
  refreshInterval = 5000,
}) => {
  const [status, setStatus] = useState<EpisodeAudioStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchStatus();

    if (autoRefresh) {
      const interval = setInterval(fetchStatus, refreshInterval);
      return () => clearInterval(interval);
    }
  }, [episodeId, autoRefresh, refreshInterval]);

  const fetchStatus = async () => {
    try {
      const data = await audioService.getEpisodeAudioStatus(episodeId);
      setStatus(data);
      setError(null);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const getSegmentStatusIcon = (segmentStatus: string) => {
    switch (segmentStatus) {
      case 'completed':
        return <CheckCircleIcon color="success" />;
      case 'failed':
        return <ErrorIcon color="error" />;
      case 'generating_audio':
      case 'processing_audio':
        return <HourglassEmptyIcon color="info" />;
      default:
        return <HourglassEmptyIcon color="disabled" />;
    }
  };

  const getSegmentStatusColor = (segmentStatus: string): 'success' | 'error' | 'info' | 'default' => {
    switch (segmentStatus) {
      case 'completed':
        return 'success';
      case 'failed':
        return 'error';
      case 'generating_audio':
      case 'processing_audio':
        return 'info';
      default:
        return 'default';
    }
  };

  if (loading) {
    return <LinearProgress />;
  }

  if (error) {
    return (
      <Alert severity="error">
        Failed to load audio status: {error}
      </Alert>
    );
  }

  if (!status) {
    return null;
  }

  const completionPercentage = audioService.getCompletionPercentage(status);

  return (
    <Card>
      <CardContent>
        <Box sx={{ mb: 3 }}>
          <Typography variant="h6" gutterBottom>
            Episode Audio Status
          </Typography>
          <Chip label={status.status} color="primary" size="small" />
        </Box>

        {/* Overall Progress */}
        <Box sx={{ mb: 3 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
            <Typography variant="body2">Overall Progress</Typography>
            <Typography variant="body2">{completionPercentage}%</Typography>
          </Box>
          <LinearProgress variant="determinate" value={completionPercentage} />
        </Box>

        {/* Episode Audio Info */}
        {status.audioFilePath && (
          <Box sx={{ mb: 3 }}>
            <Typography variant="subtitle2" gutterBottom>
              Final Audio
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Path: {status.audioFilePath}
            </Typography>
            {status.totalDurationSeconds && (
              <Typography variant="body2" color="text.secondary">
                Duration: {Math.floor(status.totalDurationSeconds / 60)}m {status.totalDurationSeconds % 60}s
              </Typography>
            )}
            {status.finalAudioUrl && (
              <Typography variant="body2">
                <a href={status.finalAudioUrl} target="_blank" rel="noopener noreferrer">
                  Download Audio
                </a>
              </Typography>
            )}
          </Box>
        )}

        {/* Segment Status List */}
        <Typography variant="subtitle2" gutterBottom>
          Segment Status ({status.segments.length} segments)
        </Typography>
        <List dense>
          {status.segments.map((segment: SegmentAudioStatus) => (
            <ListItem key={segment.segmentId}>
              <Box sx={{ mr: 2 }}>
                {getSegmentStatusIcon(segment.status)}
              </Box>
              <ListItemText
                primary={`Segment ${segment.segmentOrder}: ${segment.segmentType}`}
                secondary={
                  <>
                    {segment.durationSeconds && `Duration: ${segment.durationSeconds}s`}
                    {segment.audioFilePath && ` • Path: ${segment.audioFilePath}`}
                    {segment.errorMessage && (
                      <Typography color="error" variant="caption" display="block">
                        Error: {segment.errorMessage}
                      </Typography>
                    )}
                  </>
                }
              />
              <Chip
                label={segment.status}
                color={getSegmentStatusColor(segment.status)}
                size="small"
              />
            </ListItem>
          ))}
        </List>
      </CardContent>
    </Card>
  );
};
```

**Features**:
- ✅ Real-time status display
- ✅ Overall progress bar
- ✅ Segment-level status tracking
- ✅ Auto-refresh capability
- ✅ Download link for final audio
- ✅ Duration display
- ✅ Error message display

---

## File 4: Integration with Episode Details Page

**Update**: `frontend/src/admin/resources/episodes/EpisodeShow.tsx`

**Add to the component**:
```typescript
import { AudioControls } from './components/AudioControls';
import { AudioStatusPanel } from './components/AudioStatusPanel';

export const EpisodeShow = () => {
  const [audioStatus, setAudioStatus] = useState<EpisodeAudioStatusResponse | null>(null);

  return (
    <Show>
      <SimpleShowLayout>
        {/* ... existing fields ... */}

        {/* Audio Controls */}
        <Box sx={{ mt: 3 }}>
          <Typography variant="h6" gutterBottom>
            Audio Generation
          </Typography>
          <AudioControls
            episodeId={record?.id}
            currentStatus={record?.status}
            onStatusUpdate={setAudioStatus}
          />
        </Box>

        {/* Audio Status Panel */}
        <Box sx={{ mt: 3 }}>
          <AudioStatusPanel
            episodeId={record?.id}
            autoRefresh={record?.status === 'generating_audio' || record?.status === 'processing_audio'}
            refreshInterval={5000}
          />
        </Box>
      </SimpleShowLayout>
    </Show>
  );
};
```

---

## Testing Requirements

After making the changes, verify that:

### 1. TypeScript Compilation
```bash
cd /home/user/podforger/frontend
npm run typecheck
```

**Expected**: No TypeScript errors related to audio types

### 2. Import Check
```bash
# Verify audio service imports generated types
rg "from '@/types/api/audio.generated'" src/services/audioService.ts
```

**Expected**: Successful import statement

### 3. API Endpoint Tests (Manual)

**Test 1: Generate Episode Audio**
```bash
# From browser console or Postman
const response = await audioService.generateEpisodeAudio(456);
console.log(response);
// Expected: { episodeId: 456, status: "queued", jobId: "...", message: "..." }
```

**Test 2: Get Audio Status**
```bash
const status = await audioService.getEpisodeAudioStatus(456);
console.log(status);
// Expected: { episodeId: 456, status: "...", segments: [...] }
```

**Test 3: Concatenate Episode**
```bash
const response = await audioService.concatenateEpisode(456, { crossfadeMs: 500 });
console.log(response);
// Expected: { episodeId: 456, status: "queued", jobId: "...", message: "..." }
```

### 4. UI Component Tests

**Test AudioControls**:
- Navigate to `/admin/episodes/{id}`
- Verify "Generate Audio" button appears
- Click button - should show loading indicator
- Verify success notification appears
- Verify button disabled during processing

**Test AudioStatusPanel**:
- Status should display correctly
- Progress bar should update
- Segment list should render
- Auto-refresh should work (check network tab)

---

## Critical Rules

**DO NOT**:
- ❌ Use snake_case field names (contract uses camelCase)
- ❌ Hardcode API endpoints (use environment variable)
- ❌ Skip error handling
- ❌ Remove TypeScript type annotations
- ❌ Create custom interfaces that duplicate generated types

**DO**:
- ✅ Use generated types exclusively
- ✅ Use camelCase for all fields matching contract
- ✅ Include authentication headers
- ✅ Handle errors with ErrorResponse type
- ✅ Implement polling for async operations
- ✅ Add loading states to UI components
- ✅ Use React-Admin hooks (useNotify, useRefresh)

---

## Files to Create

| File | Purpose | Lines (~) |
|------|---------|-----------|
| `frontend/src/services/audioService.ts` | Core audio API client | ~200 |
| `frontend/src/admin/resources/episodes/components/AudioControls.tsx` | Audio action buttons | ~120 |
| `frontend/src/admin/resources/episodes/components/AudioStatusPanel.tsx` | Status display panel | ~180 |
| **TOTAL** | **3 new files** | **~500 lines** |

**Files to Update**:
- `frontend/src/admin/resources/episodes/EpisodeShow.tsx` (add audio components)

---

## Expected Outcome

After implementing these changes:

1. ✅ Audio service uses generated types (type-safe API calls)
2. ✅ All API calls use camelCase matching contract
3. ✅ TypeScript enforces correct field names at compile time
4. ✅ No runtime errors from field name mismatches
5. ✅ Polling mechanism works for async operations
6. ✅ UI components display audio status correctly
7. ✅ Generate and concatenate buttons work as expected
8. ✅ Contract serves as single source of truth

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/audio-api.yaml`
- **Generated Types**: `frontend/src/types/api/audio.generated.ts`
- **Frontend Compliance Report**: `docs/reports/contract-extraction/audio-frontend-compliance.md`
- **Backend Updates**: `docs/reports/contract-extraction/audio-backend-updates.md`

---

**Agent Instructions**: This is a GREENFIELD implementation. Create all 3 new files from scratch using the code provided above. Import generated types, use camelCase for all fields, implement all 4 API endpoints, add polling, and integrate with the episode details page. Follow React-Admin patterns and Material-UI styling conventions.
