"""
Authentication module.

F071: All authentication now handled via NextAuth.js cookies.
- app.api.dependencies.get_current_user - Cookie-based auth dependency
- app.core.nextauth - JWT validation from session cookie

Legacy FastAPI-Users authentication has been removed.
"""

__all__: list[str] = []
