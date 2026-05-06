---
name: python-best-practices
description: Write production-ready, secure, high-performance Python code following SOLID principles. Use when asked to write complex Python logic, optimize Python performance, implement secure Python code, or apply design patterns (e.g., "implement X in Python", "optimize this Python code", "make this code more secure", "refactor using SOLID").
---

# Python Best Practices

Write production-ready Python code that is secure, performant, and maintainable.

## SOLID Principles

### Single Responsibility
```python
# Bad: Multiple responsibilities
class UserManager:
    def create_user(self, data): ...
    def send_email(self, user): ...
    def generate_report(self, user): ...

# Good: Single responsibility
class UserService:
    def create_user(self, data): ...

class EmailService:
    def send_email(self, user): ...

class ReportGenerator:
    def generate_report(self, user): ...
```

### Open/Closed (Extend without modifying)
```python
from abc import ABC, abstractmethod

class PaymentProcessor(ABC):
    @abstractmethod
    def process(self, amount: float) -> bool: ...

class StripeProcessor(PaymentProcessor):
    def process(self, amount: float) -> bool:
        # Stripe-specific logic
        ...

class PayPalProcessor(PaymentProcessor):
    def process(self, amount: float) -> bool:
        # PayPal-specific logic
        ...
```

### Dependency Inversion
```python
# Bad: Depends on concrete implementation
class OrderService:
    def __init__(self):
        self.payment = StripeProcessor()  # Tight coupling

# Good: Depends on abstraction
class OrderService:
    def __init__(self, payment: PaymentProcessor):
        self.payment = payment  # Injected dependency
```

## Type Safety

```python
from typing import TypeVar, Generic, Protocol
from collections.abc import Sequence

T = TypeVar('T')

class Repository(Protocol[T]):
    def get(self, id: int) -> T | None: ...
    def list(self) -> Sequence[T]: ...
    def create(self, entity: T) -> T: ...

def process_items(items: list[str]) -> dict[str, int]:
    return {item: len(item) for item in items}
```

## Error Handling

```python
from dataclasses import dataclass

# Custom exceptions with context
@dataclass
class ServiceError(Exception):
    message: str
    code: str
    details: dict | None = None

class NotFoundError(ServiceError):
    def __init__(self, resource: str, id: int):
        super().__init__(
            message=f"{resource} with id {id} not found",
            code="NOT_FOUND",
            details={"resource": resource, "id": id}
        )

# Usage
def get_user(user_id: int) -> User:
    user = repository.get(user_id)
    if not user:
        raise NotFoundError("User", user_id)
    return user
```

## Security Patterns

### Input Validation
```python
import re
from pydantic import BaseModel, field_validator

class UserInput(BaseModel):
    email: str
    username: str

    @field_validator('email')
    @classmethod
    def validate_email(cls, v: str) -> str:
        if not re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', v):
            raise ValueError('Invalid email format')
        return v.lower()

    @field_validator('username')
    @classmethod
    def validate_username(cls, v: str) -> str:
        if not re.match(r'^[a-zA-Z0-9_]{3,20}$', v):
            raise ValueError('Username must be 3-20 alphanumeric characters')
        return v
```

### SQL Injection Prevention
```python
# Bad: String formatting
query = f"SELECT * FROM users WHERE id = {user_id}"

# Good: Parameterized query
from sqlalchemy import select, text

# SQLAlchemy ORM
query = select(User).where(User.id == user_id)

# Raw SQL with parameters
query = text("SELECT * FROM users WHERE id = :user_id")
result = await session.execute(query, {"user_id": user_id})
```

### Secret Handling
```python
import os
from functools import lru_cache
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    secret_key: str
    api_key: str

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

@lru_cache
def get_settings() -> Settings:
    return Settings()
```

## Performance Patterns

### Lazy Loading
```python
from functools import cached_property

class DataProcessor:
    def __init__(self, filepath: str):
        self.filepath = filepath

    @cached_property
    def data(self) -> list[dict]:
        # Only loads once, when first accessed
        return self._load_data()

    def _load_data(self) -> list[dict]:
        with open(self.filepath) as f:
            return json.load(f)
```

### Generators for Memory Efficiency
```python
# Bad: Loads all into memory
def get_all_users() -> list[User]:
    return [process(u) for u in large_dataset]

# Good: Yields one at a time
def get_all_users() -> Generator[User, None, None]:
    for u in large_dataset:
        yield process(u)
```

### Context Managers
```python
from contextlib import contextmanager, asynccontextmanager

@asynccontextmanager
async def database_transaction():
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
```

## Testing Patterns

```python
import pytest
from unittest.mock import Mock, AsyncMock, patch

@pytest.fixture
def mock_service():
    service = Mock(spec=UserService)
    service.get_user = AsyncMock(return_value=User(id=1, name="Test"))
    return service

@pytest.mark.asyncio
async def test_get_user(mock_service):
    result = await mock_service.get_user(1)
    assert result.name == "Test"
    mock_service.get_user.assert_called_once_with(1)
```

## Output Requirements

1. **Type hints**: All functions fully typed
2. **Error handling**: Custom exceptions with context
3. **Security**: Input validation, parameterized queries
4. **Testability**: Dependency injection, mockable
5. **Documentation**: Docstrings for public functions

## Anti-Patterns

- **Don't use `type: ignore`**: Fix the type issue
- **Don't catch bare `Exception`**: Catch specific exceptions
- **Don't use mutable defaults**: `def f(items=None): items = items or []`
- **Don't hardcode secrets**: Use environment variables
