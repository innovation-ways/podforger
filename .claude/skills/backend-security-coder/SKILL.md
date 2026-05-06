---
name: secure-backend-coding
description: Implement secure backend code with input validation, authentication security, and API protection patterns. Use when asked to write secure backend code, implement authentication, protect APIs, or fix security vulnerabilities (e.g., "secure this endpoint", "implement authentication", "fix the security issue", "protect against injection").
---

# Secure Backend Coding

Implement backend code with security as a primary concern, following defense-in-depth principles.

## Input Validation

### Pydantic Validation

```python
from pydantic import BaseModel, Field, field_validator, EmailStr
import re

class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=30)
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator('username')
    @classmethod
    def validate_username(cls, v: str) -> str:
        if not re.match(r'^[a-zA-Z0-9_]+$', v):
            raise ValueError('Username must be alphanumeric')
        return v

    @field_validator('password')
    @classmethod
    def validate_password(cls, v: str) -> str:
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain uppercase')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain lowercase')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain digit')
        return v
```

### SQL Injection Prevention

```python
from sqlalchemy import select, text

# SECURE: ORM queries
async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(
        select(User).where(User.email == email)
    )
    return result.scalar_one_or_none()

# SECURE: Parameterized raw SQL (when needed)
async def search_users(db: AsyncSession, search_term: str) -> list[User]:
    query = text("""
        SELECT * FROM users
        WHERE name ILIKE :search
        LIMIT 100
    """)
    result = await db.execute(query, {"search": f"%{search_term}%"})
    return result.fetchall()
```

## Authentication Security

### Password Hashing

```python
from passlib.context import CryptContext

pwd_context = CryptContext(
    schemes=["argon2"],
    deprecated="auto",
    argon2__memory_cost=65536,
    argon2__time_cost=3,
    argon2__parallelism=4,
)

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)
```

### JWT Token Security

```python
from datetime import datetime, timedelta
from jose import jwt, JWTError
import secrets

SECRET_KEY = settings.secret_key  # From environment
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7

def create_access_token(user_id: int) -> str:
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "exp": expire,
        "iat": datetime.utcnow(),
        "jti": secrets.token_hex(16),  # Unique token ID
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None
```

### Rate Limiting

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/auth/login")
@limiter.limit("5/minute")
async def login(request: Request, credentials: LoginRequest):
    # Login logic
    ...

@app.post("/auth/password-reset")
@limiter.limit("3/hour")
async def request_password_reset(request: Request, data: PasswordResetRequest):
    # Password reset logic
    ...
```

## Authorization

### Permission Checking

```python
from functools import wraps
from fastapi import Depends, HTTPException, status

async def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    payload = verify_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = await get_user_by_id(payload["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def require_role(allowed_roles: list[str]):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, user: User = Depends(get_current_user), **kwargs):
            if user.role not in allowed_roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Insufficient permissions"
                )
            return await func(*args, user=user, **kwargs)
        return wrapper
    return decorator

# Usage
@app.delete("/admin/users/{user_id}")
@require_role(["admin"])
async def delete_user(user_id: int, user: User = Depends(get_current_user)):
    ...
```

### Resource Ownership

```python
async def get_user_podcast(
    podcast_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Podcast:
    podcast = await db.get(Podcast, podcast_id)
    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")
    if podcast.user_id != user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    return podcast
```

## Secure Configuration

```python
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # Never default secrets
    secret_key: str
    database_url: str
    api_key: str

    # Secure defaults
    debug: bool = False
    allowed_hosts: list[str] = ["localhost"]
    cors_origins: list[str] = []

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

@lru_cache
def get_settings() -> Settings:
    return Settings()
```

## Security Headers

```python
from fastapi import FastAPI
from starlette.middleware.base import BaseHTTPMiddleware

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        return response

app.add_middleware(SecurityHeadersMiddleware)
```

## Output Requirements

1. **Validate all inputs**: Use Pydantic with strict validators
2. **Parameterize all queries**: Never string format SQL
3. **Check authorization**: Verify ownership on every operation
4. **Rate limit sensitive endpoints**: Auth, password reset
5. **Use secure configurations**: No hardcoded secrets

## Anti-Patterns

- **Don't trust user input**: Validate everything
- **Don't log sensitive data**: Mask passwords, tokens
- **Don't expose internal errors**: Generic messages to users
- **Don't use weak crypto**: bcrypt/argon2 for passwords
