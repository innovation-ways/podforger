#!/usr/bin/env python3
"""
PodTest - PodForger Test Infrastructure CLI

Usage:
    podtest run [suite]         Run tests
    podtest db [command]        Database operations
    podtest report [command]    View test reports
    podtest validate            Validate infrastructure
    podtest clean               Clean test artifacts
"""
import sys
import click
from pathlib import Path

# Add tests directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from cli.commands import run, db, report, validate, clean


@click.group()
@click.version_option(version="1.0.0", prog_name="podtest")
def cli():
    """
    🧪 PodForger Test Infrastructure

    Professional test management with database lifecycle, validation,
    and comprehensive reporting.
    """
    pass


# Register commands
cli.add_command(run.run)
cli.add_command(db.db)
cli.add_command(report.report)
cli.add_command(validate.validate)
cli.add_command(clean.clean)


if __name__ == "__main__":
    cli()
