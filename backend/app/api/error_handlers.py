"""
Custom error handlers for API responses.

Provides consistent error handling across the application.
"""
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError


async def duplicate_email_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Handle duplicate email registration errors.

    FastAPI-Users returns 422 for validation errors, but we want to return 400
    for duplicate email to match API conventions.
    """
    # Check if this is a duplicate email error
    error_detail = str(exc)

    if "duplicate key value" in error_detail.lower() and "email" in error_detail.lower():
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "detail": "User with this email already exists"
            }
        )

    # For other integrity errors, return 400 with generic message
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "detail": "A database constraint was violated"
        }
    )


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """
    Handle validation errors from Pydantic/FastAPI.

    Check if the error is related to duplicate user registration and return 400.
    Otherwise, return the standard 422 validation error.
    """
    # Check if this is a registration endpoint
    if "/auth/register" in str(request.url):
        # Check if there's a "REGISTER_USER_ALREADY_EXISTS" error in the detail
        errors = exc.errors()

        for error in errors:
            if "type" in error and "already exists" in str(error).lower():
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={
                        "detail": "User with this email already exists"
                    }
                )

    # Default validation error response
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors()}
    )
