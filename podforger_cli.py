#!/usr/bin/env python3
"""
PodForger CLI - Unified command-line interface for PodForger operations.

Usage:
    ./podforger_cli.py validate         - Validate system readiness
    ./podforger_cli.py deploy           - Deploy containers and load seed data
    ./podforger_cli.py status           - Show system status dashboard
    ./podforger_cli.py ingest-rss       - Fetch articles from RSS sources
    ./podforger_cli.py classify         - Classify article relevance
    ./podforger_cli.py generate-episode - Generate podcast episode
    ./podforger_cli.py setup            - Interactive setup wizard

Examples:
    # First time setup
    ./podforger_cli.py setup
    ./podforger_cli.py deploy

    # Daily workflow
    ./podforger_cli.py ingest-rss
    ./podforger_cli.py classify
    ./podforger_cli.py generate-episode

    # Monitoring
    ./podforger_cli.py status
    ./podforger_cli.py validate
"""

import sys
import os
from pathlib import Path

# Get absolute path to script directory to avoid path resolution issues
script_path = os.path.realpath(__file__)
script_dir = os.path.dirname(script_path)

# Add project root to Python path
sys.path.insert(0, script_dir)

# Check dependencies before importing CLI tools
from scripts.common.dependencies import ensure_dependencies
ensure_dependencies()

import click
from rich.console import Console
from rich.panel import Panel

from scripts.commands import validate, deploy, status, ingest_rss, classify, generate_episode, user_management
from scripts.common.config import PodForgerConfig

console = Console()


@click.group()
@click.version_option(version="0.1.0", prog_name="PodForger CLI")
def cli():
    """
    🎙️  PodForger CLI - AI-Powered News Podcast Generation

    Manage your PodForger deployment, from RSS ingestion to episode generation.
    """
    pass


@cli.command()
def validate_cmd():
    """Validate PodForger system readiness.

    Checks:
      • Docker containers (PostgreSQL, PgAdmin, API)
      • Database connectivity and schema
      • Minimum data requirements (podcast, casters, RSS sources)
      • Ollama LLM connectivity

    Returns exit code 0 if ready, 1 if issues found.
    """
    sys.exit(validate.main())


@cli.command()
def deploy_cmd():
    """Deploy PodForger containers and optionally load seed data.

    Interactive workflow:
      1. Start/restart Docker containers
      2. Wait for PostgreSQL health checks
      3. Optionally deploy schema via Alembic migrations
      4. Optionally load seed data (PodForger Tech Cast)

    Seed data includes:
      • 1 Podcast: "PodForger Tech Cast"
      • 3 Casters: Alex (host), Jordan (co-host), Sam (analyst)
      • 3 RSS Sources: TechCrunch, Ars Technica, The Verge
      • 5 LLM Configurations for different tasks
    """
    sys.exit(deploy.main())


@cli.command()
def status_cmd():
    """Show comprehensive system status dashboard.

    Displays:
      • System health (database, Ollama, Tavily)
      • Database statistics (podcasts, articles, episodes)
      • Recent activity (RSS fetches, classifications, episodes)
      • System readiness assessment

    Use this to monitor PodForger health and activity.
    """
    sys.exit(status.main())


@cli.command()
def ingest_rss_cmd():
    """Fetch articles from configured RSS sources.

    Behavior:
      • If <5 active sources: Ingests all automatically
      • If ≥5 active sources: Prompts for specific source selection

    Fetches full article content (not just summaries) and stores
    in database for classification.

    Run this regularly (e.g., every 6 hours) to keep content fresh.
    """
    sys.exit(ingest_rss.main())


@cli.command()
def classify_cmd():
    """Classify article relevance using LLM.

    Behavior:
      • If <5 active podcasts: Classifies for all automatically
      • If ≥5 active podcasts: Prompts for specific podcast selection

    Uses Ollama Gemma 3:4b model for efficient classification.
    Articles are marked as "relevant" or "not_relevant" based on
    podcast topic keywords.

    Run after ingesting new articles.
    """
    sys.exit(classify.main())


@cli.command()
def generate_episode_cmd():
    """Generate podcast episode from classified articles.

    Interactive workflow:
      1. Select podcast (or use default "PodForger Tech Cast")
      2. Choose episode date (default: today)
      3. Trigger generation via API
      4. Poll status every 30 seconds with live updates
      5. Display summary when complete

    Generation pipeline:
      • Fetch classified articles for date range
      • Generate topics via LLM
      • Write scripts for each segment (intro, topics, outro)
      • Generate audio via TTS
      • Concatenate and normalize audio

    Typical duration: 5-15 minutes depending on content.
    """
    sys.exit(generate_episode.main())


@cli.command()
def setup_cmd():
    """Interactive setup wizard for first-time configuration.

    Guides you through:
      1. Verifying Docker/PostgreSQL installation
      2. Configuring Ollama URL and model names
      3. (Optional) Configuring Tavily API key
      4. Generating .env file with settings
      5. Running deployment with seed data
      6. Validating complete setup

    Recommended for new PodForger installations.
    """
    console.print(
        Panel(
            "[bold cyan]🎙️  PodForger Setup Wizard[/bold cyan]\n\n"
            "Welcome to PodForger! This wizard will help you configure your system.\n\n"
            "[dim]Press Ctrl+C at any time to cancel[/dim]",
            border_style="cyan"
        )
    )

    try:
        config = PodForgerConfig()

        # Step 1: Database configuration
        console.print("\n[bold]📊 Database Configuration[/bold]")
        config.db_host = click.prompt("PostgreSQL host", default=config.db_host)
        config.db_port = click.prompt("PostgreSQL port", default=config.db_port, type=int)
        config.db_name = click.prompt("Database name", default=config.db_name)
        config.db_user = click.prompt("Database user", default=config.db_user)
        config.db_password = click.prompt("Database password", default=config.db_password, hide_input=True)

        # Step 2: Ollama configuration
        console.print("\n[bold]🤖 Ollama LLM Configuration[/bold]")
        config.ollama_url = click.prompt("Ollama URL", default=config.ollama_url)
        config.ollama_model_script = click.prompt("Model for script generation", default=config.ollama_model_script)
        config.ollama_model_classification = click.prompt("Model for classification", default=config.ollama_model_classification)
        config.ollama_model_default = click.prompt("Default model", default=config.ollama_model_default)

        # Step 3: Tavily (optional)
        console.print("\n[bold]🔍 Tavily API (Optional)[/bold]")
        console.print("[dim]Tavily is used for topic context retrieval. Skip if you don't have an API key.[/dim]")
        if click.confirm("Configure Tavily API?", default=False):
            config.tavily_api_key = click.prompt("Tavily API Key", type=str)

        # Step 4: Save configuration
        console.print("\n[bold]💾 Saving Configuration[/bold]")
        env_file = Path.cwd() / ".env"
        config.save_to_env_file(str(env_file))
        console.print(f"✅ Configuration saved to {env_file}", style="green")

        # Step 5: Setup dev users
        console.print("\n[bold]👥 Dev User Setup[/bold]")
        if click.confirm("Setup dev users for CLI authentication?", default=True):
            import asyncio
            user_setup_result = asyncio.run(user_management.setup_dev_users_interactive())
            if not user_setup_result:
                console.print("[yellow]Warning: Dev user setup incomplete[/yellow]")

        # Step 6: Run deployment
        console.print("\n[bold]🚀 Deployment[/bold]")
        if click.confirm("Run deployment now?", default=True):
            console.print("\n" + "="*60)
            sys.exit(deploy.main())
        else:
            console.print("\n[bold]Setup complete![/bold]")
            console.print("Run [cyan]./podforger_cli.py deploy[/cyan] when ready to start.")

    except click.Abort:
        console.print("\n[yellow]Setup cancelled[/yellow]")
        sys.exit(1)


# Register commands with shorter aliases
cli.add_command(validate_cmd, name="validate")
cli.add_command(deploy_cmd, name="deploy")
cli.add_command(status_cmd, name="status")
cli.add_command(ingest_rss_cmd, name="ingest-rss")
cli.add_command(classify_cmd, name="classify")
cli.add_command(generate_episode_cmd, name="generate-episode")
cli.add_command(setup_cmd, name="setup")


def main():
    """Entry point for CLI."""
    cli()


if __name__ == "__main__":
    main()
