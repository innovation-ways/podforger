"""Authentication utilities for PodForger CLI."""

import httpx
from typing import Optional
from dataclasses import dataclass

from scripts.common.utils import print_error, print_warning


@dataclass
class AuthToken:
    """JWT authentication token."""

    access_token: str
    token_type: str = "bearer"

    @property
    def headers(self) -> dict[str, str]:
        """Get authorization headers for API requests."""
        return {"Authorization": f"{self.token_type} {self.access_token}"}


class AuthClient:
    """Client for handling authentication with PodForger API."""

    def __init__(self, api_url: str):
        """Initialize auth client.

        Args:
            api_url: Base URL for PodForger API
        """
        self.api_url = api_url
        self._token: Optional[AuthToken] = None

    async def login(self, username: str, password: str) -> bool:
        """Authenticate with API and obtain JWT token.

        Args:
            username: Username for authentication
            password: Password for authentication

        Returns:
            True if authentication successful, False otherwise
        """
        try:
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
                # FastAPI-Users JWT login endpoint
                response = await client.post(
                    f"{self.api_url}/auth/jwt/login",
                    data={
                        "username": username,
                        "password": password,
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )

                if response.status_code == 200:
                    token_data = response.json()
                    self._token = AuthToken(
                        access_token=token_data["access_token"],
                        token_type=token_data.get("token_type", "bearer"),
                    )
                    return True
                elif response.status_code == 400:
                    error_detail = response.json().get("detail", "Invalid credentials")
                    print_error(f"Authentication failed: {error_detail}")
                    return False
                else:
                    print_error(f"Authentication failed with status {response.status_code}")
                    return False

        except httpx.HTTPError as e:
            print_error(f"Network error during authentication: {e}")
            return False
        except Exception as e:
            print_error(f"Unexpected error during authentication: {e}")
            return False

    @property
    def token(self) -> Optional[AuthToken]:
        """Get current authentication token."""
        return self._token

    @property
    def is_authenticated(self) -> bool:
        """Check if client has valid authentication token."""
        return self._token is not None

    def get_auth_headers(self) -> dict[str, str]:
        """Get authorization headers for authenticated requests.

        Returns:
            Dictionary with Authorization header

        Raises:
            ValueError: If not authenticated
        """
        if not self.is_authenticated:
            raise ValueError("Not authenticated. Call login() first.")

        return self._token.headers


async def authenticate_cli_user(api_url: str, username: str, password: str) -> Optional[AuthClient]:
    """Authenticate CLI user and return auth client.

    Args:
        api_url: Base URL for PodForger API
        username: Username for authentication
        password: Password for authentication

    Returns:
        Authenticated AuthClient if successful, None otherwise
    """
    auth_client = AuthClient(api_url)

    if await auth_client.login(username, password):
        return auth_client
    else:
        print_warning("Failed to authenticate. Check your credentials in .env.dev")
        return None


async def create_user(
    api_url: str,
    email: str,
    password: str,
    is_superuser: bool = False
) -> tuple[bool, str]:
    """Create a new user via API registration endpoint.

    Note: is_superuser parameter is accepted but not sent to API.
    FastAPI-Users registration endpoint doesn't support creating superusers.
    Superuser privileges must be granted via database or admin endpoints.

    Args:
        api_url: Base URL for PodForger API
        email: User email (also used as username)
        password: User password
        is_superuser: Whether user should have superuser privileges (currently unused)

    Returns:
        Tuple of (success: bool, message: str)
    """
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            response = await client.post(
                f"{api_url}/auth/register",
                json={
                    "email": email,
                    "password": password,
                },
            )

            if response.status_code == 201:
                user_data = response.json()
                return True, f"User created successfully (ID: {user_data.get('id')})"
            elif response.status_code == 400:
                error_detail = response.json().get("detail", "User already exists")
                return False, f"Failed to create user: {error_detail}"
            else:
                return False, f"Failed to create user (status {response.status_code})"

    except httpx.HTTPError as e:
        return False, f"Network error: {e}"
    except Exception as e:
        return False, f"Unexpected error: {e}"


async def check_user_exists(api_url: str, admin_username: str, admin_password: str, email: str) -> bool:
    """Check if a user exists by attempting to query users endpoint.

    Args:
        api_url: Base URL for PodForger API
        admin_username: Admin username for authentication
        admin_password: Admin password for authentication
        email: Email of user to check

    Returns:
        True if user exists, False otherwise
    """
    auth_client = AuthClient(api_url)

    if not await auth_client.login(admin_username, admin_password):
        # If admin login fails, we can't check users
        return False

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            # Try to get user list (requires admin)
            response = await client.get(
                f"{api_url}/users/",
                headers=auth_client.get_auth_headers(),
            )

            if response.status_code == 200:
                users = response.json()
                return any(user.get("email") == email for user in users)
            else:
                # Can't determine if user exists
                return False

    except Exception:
        return False
