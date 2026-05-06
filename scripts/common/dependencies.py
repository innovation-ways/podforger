"""Dependency checking for PodForger CLI."""

import sys
from typing import List, Tuple


def check_dependencies() -> Tuple[bool, List[str]]:
    """Check if all required dependencies are installed.

    Returns:
        Tuple of (all_installed: bool, missing_packages: list)
    """
    required = [
        "click",
        "rich",
        "httpx",
        "sqlalchemy",
        "asyncpg",
    ]

    missing = []
    for pkg in required:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)

    return len(missing) == 0, missing


def ensure_dependencies() -> None:
    """Ensure all dependencies are installed, exit if not.

    Prints error message and exits with code 1 if dependencies are missing.
    """
    all_installed, missing = check_dependencies()

    if not all_installed:
        print("\n❌ Missing required dependencies:")
        for pkg in missing:
            print(f"   • {pkg}")

        print("\n📦 Install with:")
        print("   pip install -r scripts/requirements.txt")
        print("\nOr install individually:")
        print(f"   pip install {' '.join(missing)}")
        print()

        sys.exit(1)
