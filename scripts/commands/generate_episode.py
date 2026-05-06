"""Episode generation command for PodForger CLI."""

import asyncio
from datetime import date, datetime
from typing import Optional

import httpx
from rich.prompt import Prompt, Confirm
from rich.table import Table
from rich.live import Live
from rich.panel import Panel

from scripts.common.config import config
from scripts.common.auth import authenticate_cli_user
from scripts.common.utils import (
    console,
    print_header,
    print_success,
    print_error,
    print_info,
    print_warning,
    format_timestamp,
)


async def fetch_podcasts(auth_headers: dict[str, str]) -> list[dict]:
    """Fetch list of active podcasts from API.

    Args:
        auth_headers: Authorization headers with JWT token

    Returns:
        List of podcast dictionaries
    """
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            response = await client.get(
                f"{config.api_url}/api/v1/podcasts/",
                headers=auth_headers
            )
            response.raise_for_status()
            data = response.json()
            return data.get("items", [])
    except httpx.HTTPError as e:
        print_error(f"Failed to fetch podcasts: {e}")
        return []
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        return []


async def trigger_episode_generation(
    podcast_id: int,
    episode_date: str,
    auth_headers: dict[str, str]
) -> tuple[bool, dict]:
    """Trigger episode generation via API.

    Args:
        podcast_id: Podcast ID
        episode_date: Episode date (YYYY-MM-DD)
        auth_headers: Authorization headers with JWT token

    Returns:
        Tuple of (success: bool, result: dict with episode_id)
    """
    try:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            response = await client.post(
                f"{config.api_url}/api/v1/episodes/generate",
                json={
                    "podcast_id": podcast_id,
                    "date": episode_date
                },
                headers=auth_headers
            )
            response.raise_for_status()
            return True, response.json()

    except httpx.HTTPError as e:
        error_detail = "Unknown error"
        try:
            error_json = e.response.json()
            error_detail = error_json.get("detail", str(e))
        except Exception:
            error_detail = str(e)

        return False, {"error": error_detail}
    except Exception as e:
        return False, {"error": str(e)}


async def get_episode_status(
    episode_id: int,
    auth_headers: dict[str, str]
) -> tuple[bool, dict]:
    """Get episode generation status.

    Args:
        episode_id: Episode ID to check
        auth_headers: Authorization headers with JWT token

    Returns:
        Tuple of (success: bool, episode_data: dict)
    """
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            response = await client.get(
                f"{config.api_url}/api/v1/episodes/{episode_id}",
                headers=auth_headers
            )
            response.raise_for_status()
            return True, response.json()

    except httpx.HTTPError as e:
        return False, {"error": str(e)}
    except Exception as e:
        return False, {"error": str(e)}


def create_status_panel(episode: dict) -> Panel:
    """Create status panel for episode generation.

    Args:
        episode: Episode data dictionary

    Returns:
        Rich Panel with status information
    """
    status = episode.get("status", "unknown")
    title = episode.get("title", "Untitled Episode")
    podcast_title = episode.get("podcast_title", "Unknown Podcast")

    # Status emoji and color
    status_map = {
        "pending": ("⏳", "yellow", "Waiting to start"),
        "generating_content": ("🔄", "cyan", "Fetching articles"),
        "generating_topics": ("🤖", "blue", "Discovering topics"),
        "writing_script": ("✍️ ", "magenta", "Writing scripts"),
        "generating_audio": ("🎤", "green", "Generating audio"),
        "processing_audio": ("🎵", "green", "Processing audio"),
        "concatenating_audio": ("🔗", "cyan", "Assembling episode"),
        "completed": ("✅", "green", "Complete"),
        "failed": ("❌", "red", "Failed"),
    }

    emoji, color, description = status_map.get(status, ("❓", "white", "Unknown"))

    # Build content
    content = f"[bold]{emoji} Status:[/bold] [{color}]{description}[/{color}]\n"
    content += f"[bold]📝 Title:[/bold] {title}\n"
    content += f"[bold]🎙️  Podcast:[/bold] {podcast_title}\n"

    # Add progress details if available
    if "progress_percentage" in episode:
        progress = episode["progress_percentage"]
        content += f"[bold]📊 Progress:[/bold] {progress}%\n"

    if "error_message" in episode and episode["error_message"]:
        content += f"\n[bold red]Error:[/bold red] {episode['error_message']}\n"

    return Panel(
        content,
        title=f"Episode #{episode.get('id')}",
        border_style=color
    )


async def poll_episode_status(
    episode_id: int,
    auth_headers: dict[str, str],
    timeout: int = 1800
) -> bool:
    """Poll episode status until completion or timeout.

    Args:
        episode_id: Episode ID to monitor
        auth_headers: Authorization headers with JWT token
        timeout: Maximum seconds to wait (default 30 minutes)

    Returns:
        True if episode completed successfully, False otherwise
    """
    print_info(f"Monitoring episode generation (ID: {episode_id})...")
    print_info("Press Ctrl+C to stop monitoring (generation will continue in background)")

    start_time = datetime.now()
    poll_interval = 30  # Check every 30 seconds

    try:
        with Live(console=console, refresh_per_second=1) as live:
            while True:
                # Check timeout
                elapsed = (datetime.now() - start_time).total_seconds()
                if elapsed > timeout:
                    print_warning(f"Timeout reached ({timeout}s). Episode may still be generating.")
                    return False

                # Fetch status
                success, episode = await get_episode_status(episode_id, auth_headers)

                if not success:
                    print_error(f"Failed to fetch status: {episode.get('error')}")
                    return False

                # Update display
                status_panel = create_status_panel(episode)
                live.update(status_panel)

                # Check if terminal state
                status = episode.get("status")

                if status == "completed":
                    await asyncio.sleep(1)  # Brief pause for final update
                    return True

                elif status == "failed":
                    await asyncio.sleep(1)
                    return False

                # Wait before next poll
                await asyncio.sleep(poll_interval)

    except KeyboardInterrupt:
        print_warning("\nMonitoring stopped. Episode generation continues in background.")
        print_info(f"Check status: ./podforger_cli.py status")
        return False


def display_podcasts(podcasts: list[dict]) -> None:
    """Display podcasts in a formatted table.

    Args:
        podcasts: List of podcast dictionaries
    """
    table = Table(title="🎙️  Available Podcasts", show_header=True, header_style="bold cyan")

    table.add_column("ID", style="cyan", justify="right")
    table.add_column("Title", style="bold")
    table.add_column("Status")

    for podcast in podcasts:
        status = "✅ Active" if podcast.get("is_active") else "❌ Inactive"
        table.add_row(
            str(podcast.get("podcast_id")),
            podcast.get("title", "Unknown"),
            status
        )

    console.print(table)


async def generate_episode() -> bool:
    """Interactive episode generation workflow.

    Returns:
        True if generation successful, False otherwise
    """
    print_header("🎙️  EPISODE GENERATION")

    # Authenticate with dev admin user
    print_info("Authenticating with API...")
    auth_client = await authenticate_cli_user(
        config.api_url,
        config.dev_user_admin,
        config.dev_user_admin_pass
    )

    if not auth_client:
        print_error("Authentication failed. Cannot proceed with episode generation.")
        return False

    auth_headers = auth_client.get_auth_headers()

    # Fetch active podcasts
    print_info("Fetching podcasts...")
    podcasts = await fetch_podcasts(auth_headers)

    if not podcasts:
        print_error("No podcasts found or API unavailable")
        return False

    active_podcasts = [p for p in podcasts if p.get("is_active")]

    if not active_podcasts:
        print_error("No active podcasts configured")
        return False

    display_podcasts(active_podcasts)

    # Get default podcast (first one, usually from seed data)
    default_podcast = active_podcasts[0]
    default_podcast_id = default_podcast["podcast_id"]
    default_podcast_title = default_podcast["title"]

    # Ask user for podcast selection
    console.print(f"\n[bold]Default:[/bold] {default_podcast_title} (ID: {default_podcast_id})")

    use_default = Confirm.ask(
        "Use default podcast?",
        default=True
    )

    if use_default:
        selected_podcast_id = default_podcast_id
        selected_podcast_title = default_podcast_title
    else:
        podcast_id_str = Prompt.ask(
            "Enter Podcast ID",
            default=str(default_podcast_id)
        )

        try:
            selected_podcast_id = int(podcast_id_str)

            # Validate podcast ID
            selected_podcast = next(
                (p for p in active_podcasts if p["podcast_id"] == selected_podcast_id),
                None
            )

            if not selected_podcast:
                print_error(f"Invalid podcast ID: {selected_podcast_id}")
                return False

            selected_podcast_title = selected_podcast["title"]

        except ValueError:
            print_error("Invalid podcast ID format")
            return False

    # Get episode date (default to today)
    today_str = date.today().strftime("%Y-%m-%d")

    episode_date = Prompt.ask(
        "Episode date (YYYY-MM-DD)",
        default=today_str
    )

    # Validate date format
    try:
        datetime.strptime(episode_date, "%Y-%m-%d")
    except ValueError:
        print_error("Invalid date format. Use YYYY-MM-DD")
        return False

    # Confirm generation
    console.print(f"\n[bold]Generation Summary:[/bold]")
    console.print(f"  • Podcast: {selected_podcast_title}")
    console.print(f"  • Date: {episode_date}")

    if not Confirm.ask("\nProceed with episode generation?", default=True):
        print_info("Episode generation cancelled")
        return False

    # Trigger generation
    print_info("Triggering episode generation...")

    success, result = await trigger_episode_generation(
        selected_podcast_id,
        episode_date,
        auth_headers
    )

    if not success:
        print_error(f"Failed to trigger generation: {result.get('error')}")

        # Provide helpful hints
        error_msg = result.get('error', '').lower()
        if 'classified' in error_msg or 'articles' in error_msg:
            console.print("\n[bold]Possible solutions:[/bold]")
            console.print("  • Run [cyan]./podforger_cli.py ingest-rss[/cyan] to fetch articles")
            console.print("  • Run [cyan]./podforger_cli.py classify[/cyan] to classify articles")

        return False

    episode_id = result.get("episode_id")

    if not episode_id:
        print_error("No episode ID returned from API")
        return False

    print_success(f"Episode generation started (ID: {episode_id})")

    # Poll status with updates
    completed = await poll_episode_status(episode_id, auth_headers, timeout=1800)  # 30 min timeout

    if completed:
        # Fetch final episode data
        success, episode = await get_episode_status(episode_id, auth_headers)

        if success:
            console.print("\n" + "=" * 60 + "\n")
            console.print(
                Panel(
                    f"[bold green]✅ EPISODE COMPLETE[/bold green]\n\n"
                    f"[bold]Title:[/bold] {episode.get('title', 'Untitled')}\n"
                    f"[bold]Duration:[/bold] {episode.get('duration_seconds', 0) // 60} minutes\n"
                    f"[bold]Segments:[/bold] {episode.get('segment_count', 0)}\n"
                    f"[bold]Topics:[/bold] {episode.get('topic_count', 0)}\n\n"
                    f"[bold]Audio File:[/bold] {episode.get('audio_file_path', 'N/A')}\n\n"
                    "[dim]Episode is ready for playback or distribution[/dim]",
                    title=f"Episode #{episode_id}",
                    border_style="green"
                )
            )

            print_success("Episode generation completed successfully!")
            return True

    else:
        # Failed or timeout
        print_error("Episode generation did not complete")

        console.print("\n[bold]Troubleshooting:[/bold]")
        console.print(f"  • Check logs: docker logs podforger-api")
        console.print(f"  • Check TTS service logs: docker logs podforger-tts")
        console.print(f"  • Check status: ./podforger_cli.py status")
        console.print(f"  • Verify TTS service: docker ps --filter name=podforger-tts")
        console.print(f"  • View episode: curl {config.api_url}/api/v1/episodes/{episode_id}")

        return False


def main():
    """CLI entry point for generate-episode command."""
    result = asyncio.run(generate_episode())
    return 0 if result else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
