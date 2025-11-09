# Implementation Prompt: F043-Part3 - User Preferences UI & Unsubscribe Flow

**Feature**: F043-Part3 - User Preferences UI & Unsubscribe Flow
**Design Document**: `docs/design/F043-Part3-User-Preferences-UI.md`
**Developer Agent**: Full-Stack Developer (Backend + Frontend)
**Estimated Effort**: 2 days
**Prerequisites**: F043-Part1 and F043-Part2 must be complete

---

## Your Mission

You are implementing the user preferences UI and CAN-SPAM compliant unsubscribe flow for PodForger email system. This includes backend API endpoints, frontend preference toggles, and one-click unsubscribe functionality.

**CRITICAL**: Follow **strict TDD (Test-Driven Development)** discipline for backend, and **TDV (Test-Driven Validation)** for frontend.

---

## Prerequisites

- [ ] F043-Part1 and F043-Part2 complete
- [ ] Read `docs/design/F043-Part3-User-Preferences-UI.md`
- [ ] Read `docs/AI_DEVELOPMENT_GUIDELINE.md`
- [ ] Database has `user_preferences` table

---

## Implementation Steps

### STEP 1: Database Schema (TDD Required)

#### 1.1 Write Migration Tests FIRST (🔴 RED)

```python
def test_unsubscribe_tokens_table_exists():
    """Test that unsubscribe_tokens table was created"""
    inspector = inspect(engine)
    assert 'unsubscribe_tokens' in inspector.get_table_names()

def test_unsubscribe_tokens_has_all_columns():
    """Test all required columns exist"""
    # token_id, user_id, token, email_type, created_at, expires_at, used_at, is_active
```

**Run tests** → Should FAIL

#### 1.2 Create Migration (🟢 GREEN)

```bash
alembic revision -m "f043_part3_unsubscribe_tokens"
```

Create table with:
- token (VARCHAR(64), UNIQUE)
- user_id (FK to users)
- email_type (VARCHAR(50), nullable)
- expires_at (defaults to now() + 90 days)
- is_active (BOOLEAN)

---

### STEP 2: Backend Services (TDD Required)

#### 2.1 Write Service Tests FIRST (🔴 RED)

```python
class TestPreferenceService:
    @pytest.mark.asyncio
    async def test_update_preference_saves_to_database(self, db_session, sample_user):
        """Should update user preference in database"""
        service = PreferenceService(db_session)

        await service.update_preferences(
            sample_user.user_id,
            {"email_weekly_digest": True}
        )

        updated_user = await db_session.get(User, sample_user.user_id)
        assert updated_user.preferences.email_weekly_digest is True

class TestUnsubscribeService:
    @pytest.mark.asyncio
    async def test_generates_secure_token(self, db_session, sample_user):
        """Should generate cryptographically secure token"""
        service = UnsubscribeService(db_session)

        token_obj = await service.generate_token(
            sample_user.user_id,
            email_type="weekly_digest"
        )

        assert len(token_obj.token) >= 32  # 256 bits
        assert token_obj.is_active is True
        assert token_obj.expires_at > datetime.utcnow()

    @pytest.mark.asyncio
    async def test_unsubscribe_with_valid_token(self, db_session, sample_user):
        """Should unsubscribe user and mark token as used"""
        service = UnsubscribeService(db_session)

        # Generate token
        token_obj = await service.generate_token(sample_user.user_id, "weekly_digest")

        # Unsubscribe
        result = await service.unsubscribe(token_obj.token)

        assert result["success"] is True
        assert result["email_type"] == "weekly_digest"

        # Check preference updated
        updated_user = await db_session.get(User, sample_user.user_id)
        assert updated_user.preferences.email_weekly_digest is False

        # Check token marked as used
        await db_session.refresh(token_obj)
        assert token_obj.used_at is not None
```

**Run tests** → Should FAIL

#### 2.2 Implement Services (🟢 GREEN)

Create `backend/app/services/preference_service.py`:

```python
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.core.logger import get_logger

logger = get_logger(__name__)

class PreferenceService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_preferences(self, user_id: int) -> dict:
        """Get user's email preferences"""
        user = await self.db.get(User, user_id)
        if not user or not user.preferences:
            return {}

        return {
            "user_id": user_id,
            "email_on_episode_complete": user.preferences.email_on_episode_complete,
            "email_on_episode_error": user.preferences.email_on_episode_error,
            "email_on_podcast_invite": user.preferences.email_on_podcast_invite,
            "email_weekly_digest": user.preferences.email_weekly_digest,
            "email_marketing": user.preferences.email_marketing,
            "theme": user.preferences.theme,
        }

    async def update_preferences(
        self, user_id: int, preferences: dict
    ) -> dict:
        """Update user's email preferences"""
        user = await self.db.get(User, user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")

        # Update preferences
        for key, value in preferences.items():
            if hasattr(user.preferences, key):
                setattr(user.preferences, key, value)

        await self.db.commit()
        await self.db.refresh(user)

        logger.info(f"Updated preferences for user {user_id}")
        return await self.get_preferences(user_id)
```

Create `backend/app/services/unsubscribe_service.py`:

```python
import secrets
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.unsubscribe_token import UnsubscribeToken
from app.models.user import User
from app.core.logger import get_logger

logger = get_logger(__name__)

class UnsubscribeService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def generate_token(
        self, user_id: int, email_type: str = None
    ) -> UnsubscribeToken:
        """Generate secure unsubscribe token"""
        token_str = secrets.token_urlsafe(32)  # 256 bits

        token = UnsubscribeToken(
            user_id=user_id,
            token=token_str,
            email_type=email_type,
            expires_at=datetime.utcnow() + timedelta(days=90),
            is_active=True
        )

        self.db.add(token)
        await self.db.commit()
        await self.db.refresh(token)

        logger.info(f"Generated unsubscribe token for user {user_id}")
        return token

    async def unsubscribe(self, token_str: str) -> dict:
        """Process unsubscribe request with token"""
        query = select(UnsubscribeToken).where(
            UnsubscribeToken.token == token_str,
            UnsubscribeToken.is_active == True,
            UnsubscribeToken.expires_at > datetime.utcnow(),
            UnsubscribeToken.used_at == None
        )
        result = await self.db.execute(query)
        token = result.scalar_one_or_none()

        if not token:
            return {"success": False, "error": "Invalid or expired token"}

        # Update user preferences
        user = await self.db.get(User, token.user_id)

        if token.email_type:
            # Unsubscribe from specific email type
            pref_field = f"email_{token.email_type}"
            if hasattr(user.preferences, pref_field):
                setattr(user.preferences, pref_field, False)
        else:
            # Unsubscribe from all emails
            user.preferences.email_on_episode_complete = False
            user.preferences.email_on_episode_error = False
            user.preferences.email_weekly_digest = False
            user.preferences.email_marketing = False

        # Mark token as used
        token.used_at = datetime.utcnow()

        await self.db.commit()

        logger.info(f"Unsubscribed user {token.user_id} from {token.email_type or 'all'}")
        return {
            "success": True,
            "email_type": token.email_type,
            "user_id": token.user_id
        }
```

**Run tests** → Should PASS

---

### STEP 3: API Endpoints (TDD Required)

Create `backend/app/api/v1/preferences.py`:

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.services.preference_service import PreferenceService
from app.schemas.preferences import PreferenceUpdate, PreferenceResponse

router = APIRouter(prefix="/users/me/preferences", tags=["preferences"])

@router.get("", response_model=PreferenceResponse)
async def get_preferences(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current user's email preferences"""
    service = PreferenceService(db)
    return await service.get_preferences(current_user.user_id)

@router.patch("", response_model=PreferenceResponse)
async def update_preferences(
    preferences: PreferenceUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update current user's email preferences"""
    service = PreferenceService(db)
    return await service.update_preferences(
        current_user.user_id,
        preferences.model_dump(exclude_unset=True)
    )
```

Create `backend/app/api/v1/unsubscribe.py`:

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.services.unsubscribe_service import UnsubscribeService

router = APIRouter(prefix="/unsubscribe", tags=["unsubscribe"])

@router.get("", response_class=HTMLResponse)
async def unsubscribe_page(
    token: str = Query(...),
    db: AsyncSession = Depends(get_db)
):
    """One-click unsubscribe page (CAN-SPAM compliant)"""
    service = UnsubscribeService(db)
    result = await service.unsubscribe(token)

    if not result["success"]:
        return """
        <html>
        <body>
            <h1>Invalid Unsubscribe Link</h1>
            <p>This unsubscribe link is invalid or has expired.</p>
        </body>
        </html>
        """

    email_type_display = result["email_type"] or "all emails"
    return f"""
    <html>
    <body>
        <h1>You've Been Unsubscribed</h1>
        <p>You will no longer receive {email_type_display}.</p>
        <p>Changed your mind? <a href="/settings/notifications">Update your preferences</a></p>
    </body>
    </html>
    """
```

---

### STEP 4: Frontend Implementation (TDV Required)

Create `frontend/app/settings/notifications/page.tsx`:

```typescript
'use client';

import { useState, useEffect } from 'react';
import { Switch } from '@/components/ui/switch';
import { Button } from '@/components/ui/button';
import { useToast } from '@/hooks/use-toast';

export default function NotificationsPage() {
  const [preferences, setPreferences] = useState({
    emailOnEpisodeComplete: true,
    emailOnEpisodeError: true,
    emailWeeklyDigest: false,
    emailMarketing: false,
  });
  const [loading, setLoading] = useState(false);
  const { toast } = useToast();

  useEffect(() => {
    // Load preferences from API
    fetchPreferences();
  }, []);

  const fetchPreferences = async () => {
    const response = await fetch('/api/v1/users/me/preferences');
    const data = await response.json();
    setPreferences(data);
  };

  const handleSave = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/v1/users/me/preferences', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(preferences),
      });

      if (response.ok) {
        toast({ title: 'Preferences saved successfully' });
      } else {
        throw new Error('Failed to save');
      }
    } catch (error) {
      toast({ title: 'Error saving preferences', variant: 'destructive' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto p-6">
      <h1 className="text-2xl font-bold mb-6">Email Notifications</h1>

      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-medium">Episode Complete</h3>
            <p className="text-sm text-gray-600">Get notified when episode is ready</p>
          </div>
          <Switch
            checked={preferences.emailOnEpisodeComplete}
            onCheckedChange={(checked) =>
              setPreferences({ ...preferences, emailOnEpisodeComplete: checked })
            }
          />
        </div>

        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-medium">Episode Failed</h3>
            <p className="text-sm text-gray-600">Get notified if episode fails</p>
          </div>
          <Switch
            checked={preferences.emailOnEpisodeError}
            onCheckedChange={(checked) =>
              setPreferences({ ...preferences, emailOnEpisodeError: checked })
            }
          />
        </div>

        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-medium">Weekly Digest</h3>
            <p className="text-sm text-gray-600">Receive weekly summary of new episodes</p>
          </div>
          <Switch
            checked={preferences.emailWeeklyDigest}
            onCheckedChange={(checked) =>
              setPreferences({ ...preferences, emailWeeklyDigest: checked })
            }
          />
        </div>

        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-medium">Marketing Emails</h3>
            <p className="text-sm text-gray-600">Product updates and special offers</p>
          </div>
          <Switch
            checked={preferences.emailMarketing}
            onCheckedChange={(checked) =>
              setPreferences({ ...preferences, emailMarketing: checked })
            }
          />
        </div>

        <Button onClick={handleSave} disabled={loading} className="w-full">
          {loading ? 'Saving...' : 'Save Preferences'}
        </Button>
      </div>
    </div>
  );
}
```

---

## Quality Gates

### Backend
- Test coverage ≥ 85%
- All tests passing
- No linting errors
- No security issues

### Frontend
- E2E tests passing
- Accessibility tests passing (keyboard, screen reader)
- Mobile-responsive (test on iPhone, Android)

---

## Definition of Done

- [ ] Database migration applied
- [ ] Backend services implemented
- [ ] API endpoints implemented
- [ ] Frontend pages implemented
- [ ] All tests passing
- [ ] Unsubscribe link works from emails
- [ ] Preference changes reflected immediately
- [ ] Documentation updated

---

**Good luck! Tests first, implementation second. 🔴🟢🔵**
