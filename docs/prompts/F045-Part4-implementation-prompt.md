# Implementation Prompt: F045-Part4 - Frontend UI

**Feature ID**: F045-Part4
**Type**: Implementation
**Prerequisites**: Parts 1-3 complete

---

## Task Overview

Implement frontend UI for Spotify integration with connection management and distribution dashboard.

**What you're building**:
- Spotify connection UI (connect/disconnect)
- Distribution dashboard (episode status)
- Free tier upgrade modal
- Manual sync/publish buttons

---

## TDD Requirements (Frontend E2E Tests)

**Coverage**: 35+ Playwright E2E tests

**Example**:
```typescript
// tests/e2e/spotify-integration.spec.ts
test('connect button visible for pro users', async ({ page }) => {
  await loginAsProUser(page)
  await page.goto('/podcasts/123/settings')

  const connectBtn = page.locator('text=Connect to Spotify')
  await expect(connectBtn).toBeVisible()
  await expect(connectBtn).toBeEnabled()
})

test('free tier users see upgrade modal', async ({ page }) => {
  await loginAsFreeUser(page)
  await page.goto('/podcasts/123/settings')

  await page.click('text=Connect to Spotify')

  await expect(page.locator('text=Upgrade to Pro')).toBeVisible()
})
```

---

## Implementation Steps

### Step 1: React Query Hooks

Create `frontend/hooks/useSpotifyIntegration.ts`:

```typescript
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'

export function useSpotifyConnectionStatus(podcastId: number) {
  return useQuery({
    queryKey: ['spotify-connection', podcastId],
    queryFn: async () => {
      const res = await fetch(`/api/v1/integrations/spotify/${podcastId}/status`)
      if (!res.ok) throw new Error('Failed to fetch connection status')
      return res.json()
    },
    refetchInterval: 10000, // Poll every 10 seconds
  })
}

export function useConnectSpotify(podcastId: number) {
  return useMutation({
    mutationFn: async () => {
      // Redirect to OAuth flow
      window.location.href = `/api/v1/integrations/spotify/connect?podcast_id=${podcastId}`
    },
  })
}

export function useDisconnectSpotify(podcastId: number) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async () => {
      const res = await fetch(`/api/v1/integrations/spotify/${podcastId}/disconnect`, {
        method: 'POST',
      })
      if (!res.ok) throw new Error('Failed to disconnect')
      return res.json()
    },
    onSuccess: () => {
      queryClient.invalidateQueries(['spotify-connection', podcastId])
    },
  })
}

export function useSpotifyDistributionStatus(podcastId: number, filter?: string) {
  return useQuery({
    queryKey: ['spotify-distribution', podcastId, filter],
    queryFn: async () => {
      const params = new URLSearchParams(filter ? { status: filter } : {})
      const res = await fetch(`/api/v1/integrations/spotify/${podcastId}/distribution-status?${params}`)
      if (!res.ok) throw new Error('Failed to fetch distribution status')
      return res.json()
    },
  })
}
```

---

### Step 2: Connection UI Component

Create `frontend/components/SpotifyConnectionSection.tsx`:

```typescript
'use client'

import { useSpotifyConnectionStatus, useConnectSpotify, useDisconnectSpotify } from '@/hooks/useSpotifyIntegration'
import { useUser } from '@/hooks/useUser'
import { useState } from 'react'

export function SpotifyConnectionSection({ podcastId }: { podcastId: number }) {
  const { data: user } = useUser()
  const { data: connection, isLoading } = useSpotifyConnectionStatus(podcastId)
  const connectMutation = useConnectSpotify(podcastId)
  const disconnectMutation = useDisconnectSpotify(podcastId)

  const [showDisconnectModal, setShowDisconnectModal] = useState(false)
  const [showUpgradeModal, setShowUpgradeModal] = useState(false)

  const handleConnect = () => {
    if (user?.subscription_tier === 'free') {
      setShowUpgradeModal(true)
      return
    }
    connectMutation.mutate()
  }

  const handleDisconnect = async () => {
    await disconnectMutation.mutateAsync()
    setShowDisconnectModal(false)
  }

  if (isLoading) return <div>Loading...</div>

  return (
    <div className="border rounded-lg p-6">
      <h3 className="text-xl font-semibold mb-4">Spotify Integration</h3>

      {connection?.connected ? (
        <div>
          <div className="flex items-center gap-2 mb-2">
            <span className="text-green-600">✅</span>
            <span className="font-medium">Connected to Spotify</span>
          </div>

          <p className="text-sm text-gray-600 mb-1">
            Email: {connection.spotify_user_email}
          </p>
          <p className="text-sm text-gray-600 mb-4">
            Connected: {new Date(connection.connected_at).toLocaleDateString()}
          </p>

          <div className="flex gap-2">
            <button className="px-4 py-2 bg-blue-600 text-white rounded">
              View Distribution Status
            </button>
            <button
              onClick={() => setShowDisconnectModal(true)}
              className="px-4 py-2 bg-red-600 text-white rounded"
            >
              Disconnect
            </button>
          </div>
        </div>
      ) : (
        <div>
          <p className="text-gray-600 mb-4">
            Distribute your podcast to Spotify automatically
          </p>

          <button
            onClick={handleConnect}
            disabled={user?.subscription_tier === 'free'}
            className="px-4 py-2 bg-green-600 text-white rounded disabled:opacity-50"
          >
            Connect to Spotify
          </button>

          {user?.subscription_tier === 'free' && (
            <p className="text-sm text-amber-600 mt-2">
              🔒 Spotify distribution requires Pro subscription
            </p>
          )}
        </div>
      )}

      {/* Disconnect Modal */}
      {showDisconnectModal && (
        <DisconnectModal
          onConfirm={handleDisconnect}
          onCancel={() => setShowDisconnectModal(false)}
        />
      )}

      {/* Upgrade Modal */}
      {showUpgradeModal && (
        <UpgradeModal onClose={() => setShowUpgradeModal(false)} />
      )}
    </div>
  )
}
```

---

### Step 3: Distribution Dashboard

Create `frontend/app/podcasts/[id]/spotify-distribution/page.tsx`:

```typescript
'use client'

import { useSpotifyDistributionStatus } from '@/hooks/useSpotifyIntegration'
import { useState } from 'react'

export default function SpotifyDistributionPage({ params }: { params: { id: string } }) {
  const podcastId = parseInt(params.id)
  const [filter, setFilter] = useState<string>('')

  const { data, isLoading } = useSpotifyDistributionStatus(podcastId, filter)

  if (isLoading) return <div>Loading...</div>

  return (
    <div className="container mx-auto p-6">
      <div className="flex justify-between mb-6">
        <h1 className="text-2xl font-bold">Spotify Distribution</h1>
        <button className="px-4 py-2 bg-blue-600 text-white rounded">
          Sync All Episodes
        </button>
      </div>

      {/* Filters */}
      <div className="flex gap-2 mb-6">
        <button
          onClick={() => setFilter('')}
          className={`px-4 py-2 rounded ${!filter ? 'bg-blue-600 text-white' : 'bg-gray-200'}`}
        >
          All
        </button>
        <button
          onClick={() => setFilter('published')}
          className={`px-4 py-2 rounded ${filter === 'published' ? 'bg-blue-600 text-white' : 'bg-gray-200'}`}
        >
          Published
        </button>
        <button
          onClick={() => setFilter('failed')}
          className={`px-4 py-2 rounded ${filter === 'failed' ? 'bg-blue-600 text-white' : 'bg-gray-200'}`}
        >
          Failed
        </button>
        <button
          onClick={() => setFilter('pending')}
          className={`px-4 py-2 rounded ${filter === 'pending' ? 'bg-blue-600 text-white' : 'bg-gray-200'}`}
        >
          Pending
        </button>
      </div>

      {/* Episode List */}
      <div className="space-y-4">
        {data?.jobs.map((job) => (
          <EpisodeDistributionCard key={job.job_id} job={job} />
        ))}
      </div>
    </div>
  )
}

function EpisodeDistributionCard({ job }) {
  const getStatusBadge = () => {
    switch (job.status) {
      case 'published':
        return <span className="text-green-600">✅ Published on Spotify</span>
      case 'failed':
        return <span className="text-red-600">❌ Failed - {job.error_message}</span>
      case 'pending':
      case 'processing':
        return <span className="text-yellow-600">🕒 Publishing in progress...</span>
      default:
        return <span className="text-gray-600">Not published</span>
    }
  }

  return (
    <div className="border rounded-lg p-4">
      <h3 className="font-semibold mb-1">{job.episode_title}</h3>
      <p className="text-sm text-gray-600 mb-2">
        Published: {new Date(job.scheduled_at).toLocaleDateString()}
      </p>

      <div className="flex items-center justify-between">
        {getStatusBadge()}

        {job.status === 'failed' && (
          <button className="px-3 py-1 bg-blue-600 text-white rounded text-sm">
            Retry
          </button>
        )}
      </div>
    </div>
  )
}
```

---

### Step 4: E2E Tests

Create `frontend/tests/e2e/spotify-integration.spec.ts`:

```typescript
import { test, expect } from '@playwright/test'

test.describe('Spotify Integration', () => {
  test('pro user can connect Spotify', async ({ page }) => {
    await loginAsProUser(page)
    await page.goto('/podcasts/123/settings')

    const connectBtn = page.locator('text=Connect to Spotify')
    await expect(connectBtn).toBeVisible()
    await expect(connectBtn).toBeEnabled()
  })

  test('free user sees upgrade modal', async ({ page }) => {
    await loginAsFreeUser(page)
    await page.goto('/podcasts/123/settings')

    await page.click('text=Connect to Spotify')

    await expect(page.locator('text=Upgrade to Pro')).toBeVisible()
  })

  test('connected state shows email and disconnect button', async ({ page }) => {
    await loginAsProUser(page)
    await mockSpotifyConnection(page, { connected: true })
    await page.goto('/podcasts/123/settings')

    await expect(page.locator('text=Connected to Spotify')).toBeVisible()
    await expect(page.locator('text=user@spotify.com')).toBeVisible()
    await expect(page.locator('button:has-text("Disconnect")')).toBeVisible()
  })

  // Add 32 more E2E tests (35 total)
})
```

---

## Definition of Done

- [ ] Connection UI implemented
- [ ] Distribution dashboard implemented
- [ ] Free tier upgrade modal
- [ ] 35+ E2E tests passing
- [ ] No accessibility errors
- [ ] Documentation updated

---

**Start with Step 1: React Query Hooks. Write E2E tests for each component. Good luck!**
