# F046 Creator Analytics Dashboard - Parts 2 & 3 Summary Documentation

**Feature**: F046 - Creator Analytics Dashboard (Complete 3-Part Implementation)
**Created**: 2025-11-09
**Status**: Planning - Part 1 Complete, Parts 2-3 Documented

---

## Overview

This document provides a comprehensive summary of F046 Parts 2 and 3, building on the foundation established in Part 1.

**Complete F046 Structure**:
- ✅ **Part 1**: Database Schema & Event Tracking (DOCUMENTED - 4 files, 3170 lines)
- 📋 **Part 2**: Backend Analytics Services & API Endpoints (THIS DOCUMENT)
- 📋 **Part 3**: Frontend Analytics Dashboard (THIS DOCUMENT)

---

## Part 1 Recap (Foundation)

**Deliverables** (Completed Documentation):
- 7 analytics database tables
- Event tracking service with privacy compliance
- 85+ tests with 85%+ coverage
- Documentation: `docs/design/F046-Part1-Database-Event-Tracking.md`

**Key Tables Created**:
- `analytics_events` - Raw event data
- `listener_sessions` - Session tracking
- `podcast_analytics_daily` - Daily podcast metrics
- `episode_analytics_daily` - Daily episode metrics
- `listener_demographics` - Audience data
- `engagement_metrics` - Retention data
- `content_performance` - Topic/caster performance

---

## Part 2: Backend Analytics Services & API Endpoints

### 2.1 Purpose

Build business logic layer for analytics aggregation, calculations, and data retrieval via RESTful API.

### 2.2 Dependencies

**REQUIRES Part 1 complete**: Analytics tables and event tracking must exist.

### 2.3 Deliverables

#### A. Analytics Aggregation Services (5 services)

**File**: `backend/app/services/analytics/`

1. **PodcastAnalyticsService** - Aggregate podcast-level metrics
   - Method: `aggregate_podcast_metrics(podcast_id, start_date, end_date)`
   - Aggregates plays, downloads, listen time, unique listeners
   - Calculates growth rates, trends
   - Populates `podcast_analytics_daily` table

2. **EpisodeAnalyticsService** - Aggregate episode-level metrics
   - Method: `aggregate_episode_metrics(episode_id, start_date, end_date)`
   - Calculates completion rates, drop-off points
   - Segments listeners by completion buckets (0-25%, 25-50%, etc.)

3. **AudienceInsightsService** - Demographic and geographic analysis
   - Method: `get_audience_demographics(podcast_id, date_range)`
   - Analyzes country, region, city distribution
   - Device type and platform breakdowns
   - Populates `listener_demographics` table

4. **EngagementAnalyticsService** - Retention and loyalty metrics
   - Method: `calculate_listener_retention(podcast_id, cohort_start_date)`
   - Identifies new vs returning listeners
   - Calculates listener status (new, active, at_risk, churned)
   - Updates `engagement_metrics` table

5. **ContentOptimizationService** - Topic and caster performance
   - Method: `analyze_content_performance(podcast_id)`
   - Ranks topics by engagement, completion rate
   - Identifies top-performing casters
   - Calculates performance scores (0-100)
   - Updates `content_performance` table

#### B. Background Jobs (Scheduled Aggregation)

**File**: `backend/app/jobs/analytics_aggregation_job.py`

**Jobs**:
1. **Hourly Aggregation** (current day)
   - Runs: Every hour at :00
   - Aggregates: Current day metrics (incremental)
   - Tables: `podcast_analytics_daily`, `episode_analytics_daily`

2. **Daily Aggregation** (historical)
   - Runs: Daily at 02:00 UTC
   - Aggregates: Previous day final metrics
   - Updates: Demographics, engagement, content performance

3. **Weekly Retention Analysis**
   - Runs: Sunday at 03:00 UTC
   - Calculates: Listener retention curves
   - Updates: Engagement metrics, listener status

**Scheduler**: APScheduler (already in project)

#### C. API Endpoints (15 endpoints)

**Router**: `backend/app/api/v1/analytics.py`

**Podcast-Level Analytics** (8 endpoints):

1. **GET `/api/v1/analytics/podcasts/{id}/overview`**
   - High-level stats: total plays, downloads, listeners
   - Response:
     ```json
     {
       "podcastId": 123,
       "totalPlays": 15420,
       "totalDownloads": 8932,
       "uniqueListeners": 3421,
       "averageCompletionRate": 67.5,
       "growthRate7Days": 12.3
     }
     ```

2. **GET `/api/v1/analytics/podcasts/{id}/performance`**
   - Time-series data: plays/downloads over time
   - Query params: `?startDate=2025-01-01&endDate=2025-11-09&granularity=daily`
   - Response: Array of daily metrics

3. **GET `/api/v1/analytics/podcasts/{id}/audience`**
   - Demographics: country, device, platform breakdowns
   - Response: Grouped counts by demographic dimension

4. **GET `/api/v1/analytics/podcasts/{id}/engagement`**
   - Retention metrics: new vs returning listeners
   - Listener status breakdown
   - Response: Engagement metrics + trends

5. **GET `/api/v1/analytics/podcasts/{id}/geography`**
   - Geographic distribution: country → region → city
   - Response: Hierarchical geographic data

6. **GET `/api/v1/analytics/podcasts/{id}/content-insights`**
   - Topic/caster performance rankings
   - Response: Top 10 topics/casters by performance score

7. **GET `/api/v1/analytics/podcasts/{id}/trends`**
   - Growth trends: daily/weekly/monthly
   - Comparative analysis vs previous period
   - Response: Trend data + percentage changes

8. **GET `/api/v1/analytics/podcasts/{id}/export`**
   - Export analytics data as CSV/JSON
   - Query param: `?format=csv&startDate=...&endDate=...`
   - Response: File download

**Episode-Level Analytics** (5 endpoints):

9. **GET `/api/v1/analytics/episodes/{id}/performance`**
   - Episode-specific metrics: plays, completion rate
   - Response: Single episode metrics

10. **GET `/api/v1/analytics/episodes/{id}/completion`**
    - Completion rate distribution (buckets: 0-25%, 25-50%, etc.)
    - Drop-off points analysis
    - Response: Bucket counts + drop-off JSON

11. **GET `/api/v1/analytics/episodes/{id}/trends`**
    - Episode performance over time
    - Day-over-day/week-over-week comparison
    - Response: Time-series trend data

12. **GET `/api/v1/analytics/episodes/{id}/demographics`**
    - Episode-specific audience breakdown
    - Response: Demographics for this episode

13. **GET `/api/v1/analytics/episodes/{id}/export`**
    - Export episode analytics as CSV/JSON
    - Response: File download

**Utility Endpoints** (2 endpoints):

14. **GET `/api/v1/analytics/date-ranges`**
    - Available date ranges for analytics
    - Response: Min/max dates with data
    - Use case: Date picker boundaries

15. **POST `/api/v1/analytics/refresh`**
    - Trigger manual aggregation (admin only)
    - Request body: `{"podcastId": 123, "startDate": "...", "endDate": "..."}`
    - Response: Job ID for tracking

#### D. Pydantic Schemas

**File**: `backend/app/schemas/analytics.py`

**Request Schemas**:
- `AnalyticsDateRangeRequest` - Start/end date validation
- `AnalyticsExportRequest` - Export format + date range
- `AnalyticsRefreshRequest` - Manual aggregation trigger

**Response Schemas** (camelCase for frontend):
- `PodcastOverviewResponse` - High-level stats
- `PerformanceMetricsResponse` - Time-series data
- `AudienceInsightsResponse` - Demographic breakdowns
- `EngagementMetricsResponse` - Retention data
- `ContentPerformanceResponse` - Topic/caster rankings
- `EpisodeAnalyticsResponse` - Episode-specific metrics

### 2.4 Test Requirements

**Target**: 85%+ test coverage

**Unit Tests** (60+ tests):
- `test_podcast_analytics_service.py` - Service logic tests (15 tests)
- `test_episode_analytics_service.py` - Episode aggregation tests (12 tests)
- `test_audience_insights_service.py` - Demographics tests (10 tests)
- `test_engagement_analytics_service.py` - Retention tests (12 tests)
- `test_content_optimization_service.py` - Performance tests (11 tests)

**Integration Tests** (20+ tests):
- `test_analytics_api_endpoints.py` - API endpoint tests (15 tests)
- `test_analytics_aggregation_e2e.py` - End-to-end aggregation (5 tests)

**Performance Tests** (5 tests):
- Aggregation job completes < 5 minutes (10K events)
- API response time < 500ms (P95)
- Concurrent API requests (100 req/s)

### 2.5 Security Considerations

**Authorization**:
- Analytics endpoints require authentication
- User can only access their own podcast analytics
- Admin can access all podcast analytics

**Rate Limiting**:
- Analytics API: 100 requests/minute per user
- Export endpoint: 5 requests/hour per user (large data)

**Data Privacy**:
- No PII exposed in API responses
- IP addresses remain hashed
- Aggregated data only (no individual listener tracking)

### 2.6 Performance Optimizations

**Caching Strategy**:
- Cache aggregated metrics (Redis, 15-minute TTL)
- Invalidate cache on new data aggregation
- Cache key: `analytics:{podcast_id}:{metric}:{date_range}`

**Query Optimization**:
- Pre-aggregated daily metrics (avoid real-time aggregation)
- Index on (podcast_id, date) for fast range queries
- Use PostgreSQL window functions for trends

**Pagination**:
- Time-series data: Paginate by date range
- Limit: Max 365 days per request (prevents huge responses)

---

## Part 3: Frontend Analytics Dashboard

### 3.1 Purpose

Build user-facing analytics dashboard for Pro users to visualize podcast performance and audience insights.

### 3.2 Dependencies

**REQUIRES Part 2 complete**: Analytics API endpoints must exist.

### 3.3 Deliverables

#### A. Dashboard Pages

**Route**: `/dashboard/podcasts/{id}/analytics`

**Page Structure**:
```
/dashboard/podcasts/{id}/analytics
├── /overview (default tab)
├── /performance
├── /audience
├── /engagement
└── /content-insights
```

#### B. Chart Components (using recharts)

**File**: `frontend/components/analytics/`

1. **OverviewCards** - Summary metrics
   - Total plays, downloads, listeners
   - 7-day growth rates
   - Component: Grid of stat cards

2. **PerformanceChart** - Time-series line chart
   - Plays/downloads over time
   - Granularity selector (daily/weekly/monthly)
   - Component: ResponsiveContainer + LineChart

3. **AudienceGeographyMap** - Geographic heatmap
   - Country-level listener distribution
   - Interactive: Click country → drill down to regions
   - Library: recharts (fallback to SVG map)

4. **DemographicsPieCharts** - Device/platform breakdown
   - Pie charts for device type, platform
   - Component: PieChart with custom labels

5. **RetentionFunnelChart** - Listener retention
   - New vs returning listeners over time
   - Stacked area chart
   - Component: AreaChart

6. **CompletionRateChart** - Episode completion distribution
   - Bar chart: Completion buckets (0-25%, 25-50%, etc.)
   - Component: BarChart

7. **ContentPerformanceTable** - Top topics/casters
   - Sortable table: Topic, Episodes, Plays, Completion Rate, Score
   - Component: TanStack Table

#### C. Filter Components

**File**: `frontend/components/analytics/filters/`

1. **DateRangePicker** - Date range selection
   - Presets: Last 7 days, Last 30 days, Last 90 days, Custom
   - Component: react-day-picker

2. **ComparisonToggle** - Compare time periods
   - Toggle: Compare with previous period
   - Shows: Current vs previous metrics side-by-side

3. **EpisodeSelector** - Multi-select episodes
   - Filter analytics by specific episodes
   - Component: Multiselect dropdown

4. **GranularitySelector** - Time granularity
   - Options: Daily, Weekly, Monthly
   - Used for performance charts

#### D. Export Functionality

**Component**: `ExportButton`

**Features**:
- Export as CSV or JSON
- Downloads current view's data
- Loading state during export
- Error handling for large exports

#### E. Real-Time Updates (Optional)

**Component**: `AnalyticsRefreshButton`

**Features**:
- Manual refresh button
- Auto-refresh toggle (every 5 minutes)
- WebSocket integration (optional, for live metrics)

### 3.4 State Management

**TanStack Query hooks**:
- `useAnalyticsOverview(podcastId, dateRange)`
- `useAnalyticsPerformance(podcastId, dateRange, granularity)`
- `useAnalyticsAudience(podcastId, dateRange)`
- `useAnalyticsEngagement(podcastId, dateRange)`
- `useAnalyticsContentInsights(podcastId)`
- `useEpisodeAnalytics(episodeId, dateRange)`

**Query Configuration**:
- Stale time: 5 minutes
- Cache time: 15 minutes
- Refetch on window focus: false (user-initiated)

### 3.5 Test Requirements

**Target**: 85%+ test coverage

**Component Tests** (20+ tests):
- Chart component rendering tests (5 tests)
- Filter interaction tests (5 tests)
- Data transformation tests (5 tests)
- Loading/error state tests (5 tests)

**E2E Tests (Playwright)** (10+ tests):
- `test_analytics_dashboard_loads_successfully.spec.ts`
- `test_date_range_filter_updates_charts.spec.ts`
- `test_export_csv_downloads_file.spec.ts`
- `test_comparison_mode_shows_deltas.spec.ts`
- `test_chart_tooltips_show_correct_data.spec.ts`
- `test_geography_map_drill_down_works.spec.ts`
- `test_analytics_requires_pro_tier.spec.ts` (authorization)
- `test_analytics_handles_no_data_gracefully.spec.ts`
- `test_analytics_responsive_on_mobile.spec.ts`
- `test_analytics_accessibility_wcag_aa.spec.ts`

### 3.6 UI/UX Requirements

**Accessibility** (WCAG 2.1 AA):
- Charts have accessible labels
- Color contrast ratios ≥ 4.5:1
- Keyboard navigation support
- Screen reader friendly

**Responsive Design**:
- Desktop: Full dashboard with all charts
- Tablet: Stacked layout, simplified charts
- Mobile: Card-based layout, essential metrics only

**Performance**:
- Initial load: < 3 seconds
- Chart render: < 500ms
- Lazy load charts (render as user scrolls)

### 3.7 Pro Tier Gating

**Authorization Check**:
```typescript
// middleware.ts
export function middleware(request: NextRequest) {
  const user = await getUser(request);

  if (!user.subscriptionTier || user.subscriptionTier === 'free') {
    return NextResponse.redirect('/pricing');
  }

  // Pro/Enterprise users can access analytics
  return NextResponse.next();
}
```

**UI Placeholder for Free Users**:
- Show analytics preview (blurred charts)
- "Upgrade to Pro" CTA
- Feature comparison table

---

## Implementation Timeline

**Part 2: Backend Services & API** (5-6 days)
- Day 1-2: Analytics aggregation services (5 services)
- Day 3-4: API endpoints (15 endpoints)
- Day 4-5: Background jobs + testing
- Day 5-6: Integration testing + performance tuning

**Part 3: Frontend Dashboard** (4-5 days)
- Day 1-2: Dashboard layout + basic charts (4 charts)
- Day 2-3: Filters + advanced charts (3 charts)
- Day 3-4: Table + export functionality
- Day 4-5: E2E testing + accessibility fixes

**Total**: 9-11 days (Part 2 + Part 3)

---

## Dependencies Between Parts

```
Part 1 (Database + Event Tracking)
  ↓
  ├─ analytics_events table populated
  ├─ listener_sessions tracked
  └─ Ready for aggregation
      ↓
Part 2 (Backend Services + API)
  ↓
  ├─ Services aggregate raw events
  ├─ API endpoints expose analytics
  └─ Background jobs update metrics
      ↓
Part 3 (Frontend Dashboard)
  ↓
  ├─ Dashboard fetches from API
  ├─ Charts visualize data
  └─ Users gain insights
```

---

## Acceptance Criteria Summary

### Part 2 ✅
- [ ] 5 analytics services implemented
- [ ] 15 API endpoints implemented
- [ ] 3 background jobs scheduled
- [ ] 80+ tests passing (60 unit + 20 integration + 5 performance)
- [ ] 85%+ test coverage
- [ ] API response time < 500ms (P95)
- [ ] Aggregation job < 5 minutes (10K events)
- [ ] Documentation updated (api-design.md)

### Part 3 ✅
- [ ] Analytics dashboard implemented (5 tabs)
- [ ] 7 chart components implemented
- [ ] 4 filter components implemented
- [ ] Export functionality working (CSV/JSON)
- [ ] 30+ tests passing (20 component + 10 E2E)
- [ ] WCAG 2.1 AA compliance verified
- [ ] Pro tier gating implemented
- [ ] Mobile responsive (tested on 3 devices)

---

## Detailed Documentation References

**Part 1** (Complete):
- Design: `docs/design/F046-Part1-Database-Event-Tracking.md` (883 lines)
- Implementation: `docs/prompts/F046-Part1-implementation-prompt.md` (1417 lines)
- Review: `docs/prompts/F046-Part1-review-prompt.md` (526 lines)
- Launch: `docs/prompts/F046-Part1-agent-launch.md` (344 lines)

**Parts 2-3** (This Document):
- Summary: `docs/design/F046-Parts2-3-Summary.md` (THIS FILE)

**For detailed Part 2 and Part 3 specifications**, AI agents should:
1. Read this summary document for scope and requirements
2. Follow the same TDD-driven workflow as Part 1
3. Reference Part 1 documentation for patterns and conventions
4. Use existing F022 (Rate Limiting) and F023 (CAPTCHA) as API endpoint examples

---

## Next Steps

1. **Implement Part 2**:
   - Use AI Developer Agent with backend-architect subagent
   - Follow TDD workflow from Part 1 implementation prompt
   - Create services → API → background jobs → tests

2. **Implement Part 3**:
   - Use AI Developer Agent with frontend-developer subagent
   - Build dashboard pages → charts → filters → E2E tests
   - Ensure Pro tier gating works

3. **Integration Testing**:
   - End-to-end flow: Event → Aggregation → API → Dashboard
   - Performance testing under load
   - Accessibility audit

4. **Documentation**:
   - Update `docs/api-design.md` with analytics endpoints
   - Update `docs/project_roadmap.md` (mark F046 complete)
   - Create user-facing analytics documentation

---

**Document Control**:
- Version: 1.0
- Created: 2025-11-09
- Status: Planning
- Parts Covered: Part 2 & Part 3
- Related: F046-Part1 (complete documentation exists)

**Document End**
