#!/usr/bin/env python3
"""
Trigger Episode Generation Script (Parallel)

Triggers episode generation for one or more podcasts in parallel, monitors
progress with a live dashboard, and generates an HTML performance report.

Usage:
    python scripts/trigger_episode_generation.py --podcast-id 13
    python scripts/trigger_episode_generation.py --podcast-id 9,13,712
    python scripts/trigger_episode_generation.py --podcast-id 9,13,712 --verbose
    python scripts/trigger_episode_generation.py --podcast-id 9,13 --skip-quota-check

Environment Variables:
    DATABASE_URL: PostgreSQL connection string (required)

Exit Codes:
    0: All episodes completed successfully
    1: General error (e.g., database connection failure)
    2: One or more episodes failed
    3: Validation error (no podcast IDs provided)
"""

import argparse
import asyncio
import os
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, date
from pathlib import Path
from typing import Any, Optional

from sqlalchemy import select, func, text, desc
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import selectinload

try:
    from sqlalchemy.ext.asyncio import async_sessionmaker
except ImportError:
    from sqlalchemy.orm import sessionmaker

    def async_sessionmaker(engine, **kwargs):
        return sessionmaker(engine, class_=AsyncSession, **kwargs)


# Detect if running in Docker container or on host
in_docker = os.path.exists("/app/app") and os.getcwd() == "/app"

if not in_docker:
    backend_path = os.path.join(os.path.dirname(__file__), "..", "backend")
    if os.path.exists(backend_path) and backend_path not in sys.path:
        sys.path.insert(0, backend_path)

from app.models.podcast import Podcast
from app.models.episode import Episode, EpisodeStatus
from app.models.task_queue import TaskQueue
from app.services.quota_service import QuotaService
from app.services.tier_service import TierService


# ============================================================================
# Configuration
# ============================================================================

POLL_INTERVAL = 3.0
MONITOR_TIMEOUT = 3600  # 1 hour

STATUS_DISPLAY = {
    EpisodeStatus.PENDING: "Pending",
    EpisodeStatus.GENERATING_CONTENT: "Fetching Articles",
    EpisodeStatus.GENERATING_TOPICS: "Generating Topics",
    EpisodeStatus.WRITING_SCRIPT: "Writing Script",
    EpisodeStatus.SCRIPT_GENERATION: "Script Generation",
    EpisodeStatus.GENERATING_AUDIO: "Generating Audio",
    EpisodeStatus.AUDIO_GENERATION: "Audio Generation",
    EpisodeStatus.PROCESSING_AUDIO: "Processing Audio",
    EpisodeStatus.CONCATENATING_AUDIO: "Concatenating Audio",
    EpisodeStatus.COMPLETED: "Completed",
    EpisodeStatus.FAILED: "Failed",
}


# ============================================================================
# Data Structures
# ============================================================================


@dataclass
class EpisodeExecutionState:
    """Tracks execution state for a single podcast episode."""

    podcast_id: int
    podcast_name: str = ""
    episode_id: Optional[int] = None
    current_status: str = "initializing"
    started_at: float = field(default_factory=time.time)
    status_changed_at: float = field(default_factory=time.time)
    is_terminal: bool = False
    is_success: bool = False
    error_message: Optional[str] = None

    @property
    def elapsed(self) -> float:
        return time.time() - self.started_at

    @property
    def status_display(self) -> str:
        return STATUS_DISPLAY.get(self.current_status, self.current_status)

    @property
    def icon(self) -> str:
        if self.is_success:
            return "✓"
        if self.is_terminal:
            return "✗"
        return "⋯"


@dataclass
class TaskTimingData:
    """Performance data for a single task."""

    task_type: str
    status: str
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_secs: Optional[float]
    error_message: Optional[str] = None


@dataclass
class EpisodePerformanceData:
    """Complete performance data for one episode."""

    podcast_id: int
    podcast_name: str
    episode_id: int
    tasks: list[TaskTimingData]
    total_duration_secs: float
    wall_clock_secs: float
    success: bool
    error_message: Optional[str] = None


# ============================================================================
# Output
# ============================================================================


class OutputLevel:
    QUIET = 0
    NORMAL = 1
    VERBOSE = 2


class Logger:
    def __init__(self, level: int):
        self.level = level
        self.start_time = time.time()

    def error(self, msg: str):
        print(msg, file=sys.stderr)

    def info(self, msg: str):
        if self.level >= OutputLevel.NORMAL:
            print(msg)

    def debug(self, msg: str):
        if self.level >= OutputLevel.VERBOSE:
            print(msg)

    def elapsed_str(self) -> str:
        e = time.time() - self.start_time
        m, s = divmod(int(e), 60)
        return f"{m:02d}:{s:02d}"


# ============================================================================
# Dashboard
# ============================================================================


class DashboardRenderer:
    """Renders live status table to terminal on status changes."""

    def __init__(self, logger: Logger):
        self.logger = logger
        self._last_snapshot: list[tuple[int, str]] = []

    def render(self, states: list[EpisodeExecutionState]) -> None:
        if self.logger.level < OutputLevel.NORMAL:
            return

        snapshot = [(s.podcast_id, s.current_status) for s in states]
        if snapshot == self._last_snapshot:
            return
        self._last_snapshot = snapshot

        ts = self.logger.elapsed_str()
        print()
        for s in sorted(states, key=lambda x: x.podcast_id):
            ep = f"Ep {s.episode_id}" if s.episode_id else "Ep ---"
            name = s.podcast_name[:30] if s.podcast_name else f"Podcast {s.podcast_id}"
            elapsed = int(s.elapsed)
            m, sec = divmod(elapsed, 60)
            dur = f"{m}m{sec:02d}s" if m else f"{sec}s"
            print(f"  [{ts}] {s.icon} {ep} ({name:<30}) | {s.status_display:<20} | {dur}")


# ============================================================================
# Episode Monitor (per-podcast coroutine)
# ============================================================================


class EpisodeMonitor:
    """Monitors a single podcast's episode generation lifecycle."""

    def __init__(
        self,
        podcast_id: int,
        session_factory,
        logger: Logger,
        dashboard: DashboardRenderer,
        all_states: list[EpisodeExecutionState],
        episode_date: date,
        skip_quota: bool = False,
    ):
        self.podcast_id = podcast_id
        self.session_factory = session_factory
        self.logger = logger
        self.dashboard = dashboard
        self.all_states = all_states
        self.episode_date = episode_date
        self.skip_quota = skip_quota
        self.state = EpisodeExecutionState(podcast_id=podcast_id)
        all_states.append(self.state)

    async def execute(self) -> EpisodeExecutionState:
        """Run the full lifecycle: validate → create → monitor."""
        try:
            async with self.session_factory() as session:
                # Fetch podcast
                podcast = await self._get_podcast(session)
                if not podcast:
                    self._fail(f"Podcast {self.podcast_id} not found")
                    return self.state

                self.state.podcast_name = podcast.title
                self._update_status("validating")
                self.dashboard.render(self.all_states)

                # Quota check
                if not self.skip_quota:
                    allowed, reason = await self._check_quota(session, podcast)
                    if not allowed:
                        self._fail(f"Quota: {reason}")
                        return self.state

                # Create episode + task
                self._update_status("creating")
                self.dashboard.render(self.all_states)
                await self._create_episode(session, podcast)

                # Monitor until terminal state
                await self._monitor(session)

            return self.state

        except Exception as e:
            self._fail(str(e))
            return self.state

    async def _get_podcast(self, session: AsyncSession) -> Optional[Podcast]:
        result = await session.execute(
            select(Podcast).where(Podcast.podcast_id == self.podcast_id)
        )
        return result.scalar_one_or_none()

    async def _check_quota(
        self, session: AsyncSession, podcast: Podcast
    ) -> tuple[bool, str]:
        duration_minutes = podcast.get_calculated_duration_minutes()
        user_id = podcast.user_id

        tier_service = TierService(session)
        quota_service = QuotaService(session, tier_service)

        single_check = await quota_service.check_single_episode_limit(user_id)
        if not single_check["allowed"]:
            return False, single_check["reason"]

        quota_check = await quota_service.can_generate_episode(
            user_id=user_id, requested_duration_minutes=duration_minutes
        )
        if not quota_check["allowed"]:
            return False, quota_check["reason"]

        return True, "OK"

    async def _create_episode(
        self, session: AsyncSession, podcast: Podcast
    ) -> None:
        result = await session.execute(
            select(func.max(Episode.episode_number)).where(
                Episode.podcast_id == self.podcast_id
            )
        )
        max_num = result.scalar()
        next_num = (max_num or 0) + 1

        episode = Episode(
            podcast_id=self.podcast_id,
            episode_number=next_num,
            title=f"Episode {next_num}",
            status="pending",
        )
        session.add(episode)
        await session.flush()

        self.state.episode_id = episode.episode_id

        task = TaskQueue(
            task_type="episode_generation",
            priority=5,
            status="pending",
            task_payload={"episode_id": episode.episode_id},
        )
        session.add(task)
        await session.flush()
        await session.commit()

        self.logger.debug(
            f"  Created episode {episode.episode_id} (task) for podcast {self.podcast_id}"
        )

    async def _monitor(self, session: AsyncSession) -> None:
        start = time.time()

        while (time.time() - start) < MONITOR_TIMEOUT:
            await asyncio.sleep(POLL_INTERVAL)

            # Query raw status column to bypass SQLAlchemy identity map cache
            result = await session.execute(
                select(Episode.status).where(
                    Episode.episode_id == self.state.episode_id
                )
            )
            status = result.scalar_one_or_none()

            if status is None:
                self._fail("Episode disappeared from database")
                return

            if status != self.state.current_status:
                self._update_status(status)
                self.dashboard.render(self.all_states)

            if status == EpisodeStatus.COMPLETED:
                self.state.is_terminal = True
                self.state.is_success = True
                self.dashboard.render(self.all_states)
                return

            if status == EpisodeStatus.FAILED:
                self._fail("Episode generation failed (check worker logs)")
                return

        self._fail(f"Timeout after {MONITOR_TIMEOUT}s")

    def _update_status(self, status: str) -> None:
        self.state.current_status = status
        self.state.status_changed_at = time.time()

    def _fail(self, message: str) -> None:
        self.state.is_terminal = True
        self.state.error_message = message
        self.state.current_status = "failed"
        self.dashboard.render(self.all_states)
        self.logger.debug(f"  ✗ Podcast {self.podcast_id}: {message}")


# ============================================================================
# Performance Data Collection
# ============================================================================


async def collect_performance_data(
    session: AsyncSession, states: list[EpisodeExecutionState]
) -> list[EpisodePerformanceData]:
    """Query task_queue for timing data on all episodes."""
    results = []

    for state in states:
        if not state.episode_id:
            continue

        query_result = await session.execute(
            text("""
                SELECT task_type, status, started_at, completed_at,
                       EXTRACT(EPOCH FROM (completed_at - started_at)) as duration_secs,
                       error_message
                FROM task_queue
                WHERE task_payload->>'episode_id' = :episode_id
                ORDER BY task_id
            """),
            {"episode_id": str(state.episode_id)},
        )

        tasks = []
        total_dur = 0.0
        for row in query_result:
            t = TaskTimingData(
                task_type=row.task_type,
                status=row.status,
                started_at=row.started_at,
                completed_at=row.completed_at,
                duration_secs=float(row.duration_secs) if row.duration_secs is not None else None,
                error_message=row.error_message,
            )
            tasks.append(t)
            if t.duration_secs:
                total_dur += t.duration_secs

        results.append(
            EpisodePerformanceData(
                podcast_id=state.podcast_id,
                podcast_name=state.podcast_name,
                episode_id=state.episode_id,
                tasks=tasks,
                total_duration_secs=total_dur,
                wall_clock_secs=state.elapsed,
                success=state.is_success,
                error_message=state.error_message,
            )
        )

    return results


# ============================================================================
# HTML Report Generator
# ============================================================================


def _fmt_dur(secs: Optional[float]) -> str:
    if secs is None:
        return "N/A"
    if secs < 60:
        return f"{secs:.1f}s"
    m, s = divmod(int(secs), 60)
    return f"{m}m {s:02d}s"


def generate_html_report(
    perf_data: list[EpisodePerformanceData], output_dir: str
) -> str:
    """Generate HTML performance report. Returns filepath."""
    os.makedirs(output_dir, exist_ok=True)
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M")
    filename = f"{ts}_episode_performance.html"
    filepath = os.path.join(output_dir, filename)

    total_eps = len(perf_data)
    success_n = sum(1 for d in perf_data if d.success)
    fail_n = total_eps - success_n
    total_wall = max((d.wall_clock_secs for d in perf_data), default=0)
    avg_task = (
        sum(d.total_duration_secs for d in perf_data) / total_eps
        if total_eps
        else 0
    )

    # Build summary cards
    summary_html = f"""
    <section class="summary">
        <h2>Summary</h2>
        <div class="stats-grid">
            <div class="stat-card"><div class="stat-value">{total_eps}</div><div class="stat-label">Episodes</div></div>
            <div class="stat-card success"><div class="stat-value">{success_n}</div><div class="stat-label">Succeeded</div></div>
            <div class="stat-card {"failure" if fail_n else ""}"><div class="stat-value">{fail_n}</div><div class="stat-label">Failed</div></div>
            <div class="stat-card"><div class="stat-value">{_fmt_dur(total_wall)}</div><div class="stat-label">Wall Clock</div></div>
            <div class="stat-card"><div class="stat-value">{_fmt_dur(avg_task)}</div><div class="stat-label">Avg Task Time</div></div>
        </div>
    </section>"""

    # Build per-episode sections
    episodes_html = ""
    for ep in perf_data:
        sc = "success" if ep.success else "failure"
        badge = "Completed" if ep.success else "Failed"
        rows = ""
        for t in ep.tasks:
            pct = (
                (t.duration_secs / ep.total_duration_secs * 100)
                if ep.total_duration_secs and t.duration_secs
                else 0
            )
            rows += f"""<tr>
                <td>{t.task_type}</td>
                <td class="{'' if t.status == 'completed' else 'failure'}">{t.status}</td>
                <td>{_fmt_dur(t.duration_secs)}</td>
                <td><div class="bar-wrap"><div class="bar-fill" style="width:{pct:.0f}%"></div></div><span class="pct">{pct:.1f}%</span></td>
            </tr>"""

        err_html = ""
        if ep.error_message:
            err_html = f'<div class="error-box">{ep.error_message}</div>'

        episodes_html += f"""
        <div class="ep-card {sc}">
            <div class="ep-header">
                <h3>Episode {ep.episode_id} &mdash; {ep.podcast_name}</h3>
                <span class="badge {sc}">{badge}</span>
            </div>
            <div class="ep-meta">
                Podcast ID: {ep.podcast_id} &bull;
                Task time: {_fmt_dur(ep.total_duration_secs)} &bull;
                Wall clock: {_fmt_dur(ep.wall_clock_secs)}
            </div>
            {err_html}
            <table>
                <thead><tr><th>Task</th><th>Status</th><th>Duration</th><th>% of Total</th></tr></thead>
                <tbody>{rows}</tbody>
            </table>
        </div>"""

    # Build comparison chart (if 2+ episodes)
    comparison_html = ""
    if len(perf_data) >= 2:
        max_dur = max(d.total_duration_secs for d in perf_data) or 1
        bars = ""
        for ep in sorted(perf_data, key=lambda x: x.total_duration_secs, reverse=True):
            w = ep.total_duration_secs / max_dur * 100
            sc = "success" if ep.success else "failure"
            bars += f"""
            <div class="cmp-row">
                <div class="cmp-label">Ep {ep.episode_id} ({ep.podcast_name[:25]})</div>
                <div class="cmp-bar-wrap"><div class="cmp-bar {sc}" style="width:{w:.0f}%">{_fmt_dur(ep.total_duration_secs)}</div></div>
            </div>"""
        comparison_html = f"""
        <section>
            <h2>Comparison</h2>
            {bars}
        </section>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Episode Performance Report &mdash; {ts}</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f0f2f5;padding:2rem;color:#1f2937;line-height:1.6}}
.container{{max-width:1100px;margin:0 auto;background:#fff;border-radius:12px;box-shadow:0 4px 24px rgba(0,0,0,.08);overflow:hidden}}
header{{background:linear-gradient(135deg,#4f46e5,#7c3aed);color:#fff;padding:2rem;text-align:center}}
header h1{{font-size:1.6rem;margin-bottom:.3rem}}
header p{{opacity:.85;font-size:.85rem}}
section{{padding:1.5rem 2rem;border-bottom:1px solid #e5e7eb}}
section:last-of-type{{border-bottom:none}}
h2{{font-size:1.25rem;margin-bottom:1rem;color:#1f2937}}
.stats-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:.75rem}}
.stat-card{{background:#f9fafb;border:1px solid #e5e7eb;border-radius:8px;padding:1rem;text-align:center}}
.stat-card.success{{background:#ecfdf5;border-color:#10b981}}
.stat-card.failure{{background:#fef2f2;border-color:#ef4444}}
.stat-value{{font-size:1.6rem;font-weight:700}}
.stat-label{{color:#6b7280;font-size:.8rem;margin-top:.25rem}}
.ep-card{{background:#f9fafb;border-radius:8px;padding:1.25rem;margin-bottom:1.25rem;border-left:4px solid #4f46e5}}
.ep-card.failure{{border-left-color:#ef4444}}
.ep-header{{display:flex;justify-content:space-between;align-items:center;margin-bottom:.5rem}}
.ep-header h3{{font-size:1.05rem}}
.badge{{padding:.2rem .7rem;border-radius:10px;font-size:.78rem;font-weight:600}}
.badge.success{{background:#ecfdf5;color:#059669}}
.badge.failure{{background:#fef2f2;color:#dc2626}}
.ep-meta{{font-size:.82rem;color:#6b7280;margin-bottom:.75rem}}
.error-box{{background:#fef2f2;border-left:3px solid #ef4444;padding:.6rem .8rem;margin-bottom:.75rem;border-radius:4px;color:#991b1b;font-size:.85rem}}
table{{width:100%;border-collapse:collapse;font-size:.88rem}}
thead th{{background:#f3f4f6;padding:.6rem .75rem;text-align:left;font-weight:600;color:#374151}}
tbody td{{padding:.55rem .75rem;border-top:1px solid #e5e7eb}}
td.failure{{color:#dc2626;font-weight:600}}
.bar-wrap{{display:inline-block;width:90px;height:16px;background:#e5e7eb;border-radius:8px;overflow:hidden;vertical-align:middle;margin-right:.4rem}}
.bar-fill{{height:100%;background:linear-gradient(90deg,#4f46e5,#7c3aed);border-radius:8px}}
.pct{{font-size:.82rem;color:#6b7280}}
.cmp-row{{display:flex;align-items:center;margin-bottom:.6rem}}
.cmp-label{{width:230px;font-size:.85rem;color:#4b5563;flex-shrink:0}}
.cmp-bar-wrap{{flex:1;background:#f3f4f6;border-radius:6px;overflow:hidden}}
.cmp-bar{{height:34px;display:flex;align-items:center;justify-content:flex-end;padding:0 .8rem;color:#fff;font-weight:600;font-size:.82rem;min-width:60px}}
.cmp-bar.success{{background:linear-gradient(90deg,#10b981,#059669)}}
.cmp-bar.failure{{background:linear-gradient(90deg,#ef4444,#dc2626)}}
footer{{background:#f9fafb;padding:1rem;text-align:center;color:#9ca3af;font-size:.8rem}}
</style>
</head>
<body>
<div class="container">
    <header>
        <h1>Episode Generation Performance Report</h1>
        <p>{datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")}</p>
    </header>
    {summary_html}
    <section>
        <h2>Episode Breakdown</h2>
        {episodes_html}
    </section>
    {comparison_html}
    <footer>PodForger Performance Analytics</footer>
</div>
</body>
</html>"""

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html)

    return filepath


# ============================================================================
# Main
# ============================================================================


async def main(args: argparse.Namespace) -> int:
    # Logger
    if args.quiet:
        level = OutputLevel.QUIET
    elif args.verbose:
        level = OutputLevel.VERBOSE
    else:
        level = OutputLevel.NORMAL
    logger = Logger(level)

    # Parse podcast IDs
    try:
        podcast_ids = [int(pid.strip()) for pid in args.podcast_id.split(",") if pid.strip()]
    except ValueError:
        logger.error(f"ERROR: Invalid --podcast-id format: '{args.podcast_id}'. Use comma-separated integers.")
        return 3
    if not podcast_ids:
        logger.error("ERROR: No podcast IDs provided.")
        return 3

    # Parse date
    if args.date:
        try:
            episode_date = datetime.strptime(args.date, "%Y-%m-%d").date()
        except ValueError:
            logger.error(f"ERROR: Invalid date format '{args.date}'. Use YYYY-MM-DD")
            return 1
    else:
        episode_date = date.today()

    # Database
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        logger.error("ERROR: DATABASE_URL environment variable not set")
        return 1
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+asyncpg://", 1)

    logger.info(f"Launching episode generation for {len(podcast_ids)} podcast(s): {podcast_ids}")
    logger.info(f"Episode date: {episode_date}")

    engine = create_async_engine(database_url, echo=False)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    dashboard = DashboardRenderer(logger)
    all_states: list[EpisodeExecutionState] = []

    try:
        # Create monitors
        monitors = [
            EpisodeMonitor(
                podcast_id=pid,
                session_factory=session_factory,
                logger=logger,
                dashboard=dashboard,
                all_states=all_states,
                episode_date=episode_date,
                skip_quota=args.skip_quota_check,
            )
            for pid in podcast_ids
        ]

        # Launch all in parallel
        await asyncio.gather(
            *(m.execute() for m in monitors),
            return_exceptions=True,
        )

        # Final dashboard
        dashboard.render(all_states)

        # Collect performance data
        logger.info("\nCollecting performance data...")
        async with session_factory() as session:
            perf_data = await collect_performance_data(session, all_states)

        # Generate HTML report
        script_dir = os.path.dirname(os.path.abspath(__file__))
        report_dir = os.path.join(script_dir, "reports")
        report_path = generate_html_report(perf_data, report_dir)
        logger.info(f"Report saved: {report_path}")

        # Final summary
        success_n = sum(1 for s in all_states if s.is_success)
        total_n = len(all_states)
        print(f"\n{'='*60}")
        print(f"RESULT: {success_n}/{total_n} episodes completed successfully")
        for s in sorted(all_states, key=lambda x: x.podcast_id):
            icon = s.icon
            ep = s.episode_id or "---"
            dur = _fmt_dur(s.elapsed)
            err = f" ({s.error_message})" if s.error_message else ""
            print(f"  {icon} Podcast {s.podcast_id} → Episode {ep} | {s.status_display} | {dur}{err}")
        print(f"{'='*60}")

        return 0 if success_n == total_n else 2

    except Exception as e:
        logger.error(f"ERROR: {e}")
        if logger.level >= OutputLevel.VERBOSE:
            import traceback
            traceback.print_exc()
        return 1
    finally:
        await engine.dispose()


# ============================================================================
# CLI Entry Point
# ============================================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Trigger parallel episode generation for one or more podcasts",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --podcast-id 13
  %(prog)s --podcast-id 9,13,712 --verbose
  %(prog)s --podcast-id 9,13 --date 2026-01-30 --skip-quota-check
        """,
    )

    parser.add_argument(
        "--podcast-id",
        required=True,
        type=str,
        help="Comma-separated podcast IDs (e.g., 9,13,712)",
    )
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="Episode date in YYYY-MM-DD format (default: today)",
    )

    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument(
        "--verbose", action="store_true", help="Verbose output"
    )
    output_group.add_argument(
        "--quiet", action="store_true", help="Errors and summary only"
    )

    parser.add_argument(
        "--skip-quota-check",
        action="store_true",
        help="Skip quota validation",
    )

    args = parser.parse_args()
    exit_code = asyncio.run(main(args))
    sys.exit(exit_code)
