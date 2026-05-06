"""Shared utility functions for PodForger CLI."""

import asyncio
import sys
from typing import Optional
from datetime import datetime

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from rich.console import Console
from rich.table import Table
from rich.panel import Panel


console = Console()


class Colors:
    """ANSI color codes for terminal output."""

    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    RESET = "\033[0m"
    BOLD = "\033[1m"


def print_success(message: str) -> None:
    """Print success message in green."""
    console.print(f"✅ {message}", style="bold green")


def print_error(message: str) -> None:
    """Print error message in red."""
    console.print(f"❌ {message}", style="bold red")


def print_warning(message: str) -> None:
    """Print warning message in yellow."""
    console.print(f"⚠️  {message}", style="bold yellow")


def print_info(message: str) -> None:
    """Print info message in blue."""
    console.print(f"ℹ️  {message}", style="bold blue")


def print_header(title: str) -> None:
    """Print section header."""
    console.print(f"\n[bold cyan]{'═' * 60}[/bold cyan]")
    console.print(f"[bold cyan]{title.center(60)}[/bold cyan]")
    console.print(f"[bold cyan]{'═' * 60}[/bold cyan]\n")


async def check_database_connectivity(db_url: str) -> tuple[bool, Optional[str]]:
    """Check if database is accessible.

    Args:
        db_url: PostgreSQL connection URL

    Returns:
        Tuple of (success: bool, error_message: Optional[str])
    """
    try:
        engine = create_async_engine(db_url, echo=False)
        async with engine.begin() as conn:
            result = await conn.execute(text("SELECT 1"))
            result.scalar()
        await engine.dispose()
        return True, None
    except Exception as e:
        return False, str(e)


async def check_ollama_connectivity(ollama_url: str, model_name: str) -> tuple[bool, Optional[str]]:
    """Check if Ollama is accessible and model is available.

    Args:
        ollama_url: Ollama API URL
        model_name: Model name to check

    Returns:
        Tuple of (success: bool, error_message: Optional[str])
    """
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            # Check if Ollama is running
            response = await client.get(f"{ollama_url}/api/tags")
            if response.status_code != 200:
                return False, f"Ollama API returned status {response.status_code}"

            # Check if model exists
            models = response.json().get("models", [])
            model_names = [m.get("name", "") for m in models]

            if model_name not in model_names:
                return False, f"Model '{model_name}' not found. Available: {', '.join(model_names)}"

            return True, None
    except httpx.ConnectError:
        return False, f"Could not connect to Ollama at {ollama_url}"
    except Exception as e:
        return False, str(e)


async def get_database_session(db_url: str) -> AsyncSession:
    """Create database session.

    Args:
        db_url: PostgreSQL connection URL

    Returns:
        AsyncSession for database operations
    """
    engine = create_async_engine(db_url, echo=False)
    async with engine.begin() as conn:
        session = AsyncSession(bind=conn)
        return session


async def execute_sql_file(db_url: str, sql_file_path: str) -> tuple[bool, Optional[str]]:
    """Execute SQL file against database.

    Args:
        db_url: PostgreSQL connection URL
        sql_file_path: Path to SQL file

    Returns:
        Tuple of (success: bool, error_message: Optional[str])
    """
    try:
        with open(sql_file_path, "r") as f:
            sql_content = f.read()

        engine = create_async_engine(db_url, echo=False)
        async with engine.begin() as conn:
            # Split by semicolon and execute each statement
            statements = [s.strip() for s in sql_content.split(";") if s.strip()]
            for statement in statements:
                if statement:
                    await conn.execute(text(statement))

        await engine.dispose()
        return True, None
    except Exception as e:
        return False, str(e)


def confirm_action(message: str, default: bool = False) -> bool:
    """Prompt user for yes/no confirmation.

    Args:
        message: Confirmation message
        default: Default choice if user just presses Enter

    Returns:
        True if user confirms, False otherwise
    """
    default_str = "Y/n" if default else "y/N"
    response = input(f"{message} [{default_str}]: ").strip().lower()

    if not response:
        return default

    return response in ["y", "yes"]


def get_user_input(prompt: str, default: Optional[str] = None) -> str:
    """Get user input with optional default value.

    Args:
        prompt: Input prompt message
        default: Default value if user just presses Enter

    Returns:
        User input or default value
    """
    if default:
        response = input(f"{prompt} [{default}]: ").strip()
        return response if response else default
    else:
        return input(f"{prompt}: ").strip()


def create_status_table(title: str, rows: list[tuple[str, str, str]]) -> Table:
    """Create a Rich table for status display.

    Args:
        title: Table title
        rows: List of tuples (icon, label, value)

    Returns:
        Rich Table object
    """
    table = Table(title=title, show_header=False, box=None)
    table.add_column("Status", style="bold")
    table.add_column("Label")
    table.add_column("Value", style="cyan")

    for icon, label, value in rows:
        table.add_row(icon, label, value)

    return table


async def wait_for_container_health(
    container_name: str,
    max_wait_seconds: int = 30,
    check_interval: float = 2.0
) -> bool:
    """Wait for Docker container to be healthy.

    Args:
        container_name: Name of container to check
        max_wait_seconds: Maximum time to wait
        check_interval: Seconds between checks

    Returns:
        True if container became healthy, False if timeout
    """
    import subprocess

    elapsed = 0.0
    while elapsed < max_wait_seconds:
        try:
            result = subprocess.run(
                ["docker", "inspect", "--format", "{{.State.Health.Status}}", container_name],
                capture_output=True,
                text=True,
                check=True
            )
            status = result.stdout.strip()

            if status == "healthy":
                return True

            await asyncio.sleep(check_interval)
            elapsed += check_interval
        except subprocess.CalledProcessError:
            # Container might not exist or doesn't have health check
            return False

    return False


def format_timestamp(dt: Optional[datetime]) -> str:
    """Format datetime for display.

    Args:
        dt: Datetime to format

    Returns:
        Formatted string like "2 hours ago" or "Never"
    """
    if not dt:
        return "Never"

    now = datetime.now()
    delta = now - dt

    if delta.days > 0:
        return f"{delta.days} day{'s' if delta.days > 1 else ''} ago"

    hours = delta.seconds // 3600
    if hours > 0:
        return f"{hours} hour{'s' if hours > 1 else ''} ago"

    minutes = delta.seconds // 60
    if minutes > 0:
        return f"{minutes} minute{'s' if minutes > 1 else ''} ago"

    return "Just now"
