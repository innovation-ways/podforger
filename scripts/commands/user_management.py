"""User management utilities for PodForger CLI setup."""

import asyncio
from rich.prompt import Confirm

from scripts.common.config import config
from scripts.common.auth import create_user, check_user_exists, authenticate_cli_user
from scripts.common.utils import (
    console,
    print_success,
    print_error,
    print_info,
    print_warning,
)


async def check_dev_users_exist() -> tuple[bool, bool]:
    """Check if dev users already exist.

    Returns:
        Tuple of (admin_exists: bool, client_exists: bool)
    """
    print_info("Checking if dev users exist...")

    # Try to authenticate with each user
    admin_client = await authenticate_cli_user(
        config.api_url,
        config.dev_user_admin,
        config.dev_user_admin_pass
    )

    client_client = await authenticate_cli_user(
        config.api_url,
        config.dev_user_client,
        config.dev_user_client_pass
    )

    admin_exists = admin_client is not None
    client_exists = client_client is not None

    return admin_exists, client_exists


async def create_dev_users() -> bool:
    """Create dev admin and client users.

    Returns:
        True if both users created successfully, False otherwise
    """
    print_info("Creating dev users...")

    # Create admin user (superuser)
    console.print("\n[bold]Creating admin user...[/bold]")
    admin_success, admin_msg = await create_user(
        config.api_url,
        config.dev_user_admin,
        config.dev_user_admin_pass,
        is_superuser=True
    )

    if admin_success:
        print_success(f"Admin user created: {config.dev_user_admin}")
    else:
        if "already exists" in admin_msg.lower():
            print_warning(f"Admin user already exists: {config.dev_user_admin}")
        else:
            print_error(f"Failed to create admin user: {admin_msg}")
            return False

    # Create client user (regular user)
    console.print("\n[bold]Creating client user...[/bold]")
    client_success, client_msg = await create_user(
        config.api_url,
        config.dev_user_client,
        config.dev_user_client_pass,
        is_superuser=False
    )

    if client_success:
        print_success(f"Client user created: {config.dev_user_client}")
    elif "already exists" in client_msg.lower():
        print_warning(f"Client user already exists: {config.dev_user_client}")
    else:
        print_error(f"Failed to create client user: {client_msg}")
        return False

    return True


async def delete_and_recreate_users() -> bool:
    """Delete and recreate dev users.

    Uses direct database access to delete existing users, then recreates them.

    Returns:
        True if users recreated successfully, False otherwise
    """
    print_info("Deleting existing dev users...")

    try:
        # Import asyncpg for direct database access
        import asyncpg

        # Connect to database using config
        conn = await asyncpg.connect(
            host=config.db_host,
            port=config.db_port,
            database=config.db_name,
            user=config.db_user,
            password=config.db_password
        )

        # Delete dev users
        deleted = await conn.execute(
            """
            DELETE FROM users
            WHERE email IN ($1, $2)
            """,
            config.dev_user_admin,
            config.dev_user_client
        )

        await conn.close()

        print_success(f"Deleted existing users")

    except Exception as e:
        print_error(f"Failed to delete users: {e}")
        print_warning("Attempting to create users anyway...")

    # Create users
    return await create_dev_users()


async def setup_dev_users_interactive() -> bool:
    """Interactive setup for dev users.

    Returns:
        True if setup successful, False otherwise
    """
    console.print("\n[bold cyan]👥 Dev User Setup[/bold cyan]")
    console.print(
        "[dim]Dev users are used for CLI authentication during development.[/dim]\n"
    )

    # Check if users exist
    admin_exists, client_exists = await check_dev_users_exist()

    if admin_exists and client_exists:
        console.print("✅ Both dev users already exist:")
        console.print(f"   • Admin: {config.dev_user_admin}")
        console.print(f"   • Client: {config.dev_user_client}")

        if Confirm.ask("\nRecreate dev users?", default=False):
            return await delete_and_recreate_users()
        else:
            print_info("Using existing dev users")
            return True

    elif admin_exists or client_exists:
        console.print("[yellow]⚠️  Partial setup detected:[/yellow]")
        if admin_exists:
            console.print(f"   ✅ Admin exists: {config.dev_user_admin}")
        else:
            console.print(f"   ❌ Admin missing: {config.dev_user_admin}")

        if client_exists:
            console.print(f"   ✅ Client exists: {config.dev_user_client}")
        else:
            console.print(f"   ❌ Client missing: {config.dev_user_client}")

        if Confirm.ask("\nCreate missing users?", default=True):
            return await create_dev_users()
        else:
            print_warning("Dev user setup incomplete")
            return False

    else:
        console.print("ℹ️  No dev users found")

        if Confirm.ask("Create dev users now?", default=True):
            return await create_dev_users()
        else:
            print_warning("Skipping dev user creation")
            print_info("You can create them later by running setup again")
            return False


def main():
    """CLI entry point for user management."""
    result = asyncio.run(setup_dev_users_interactive())
    return 0 if result else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
