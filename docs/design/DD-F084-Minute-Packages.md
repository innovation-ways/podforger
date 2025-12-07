# DD-F084: A La Carte Minute Packages

**Feature ID**: F084
**Status**: Draft
**Author**: Claude Code
**Created**: 2025-12-06
**Last Updated**: 2025-12-06
**Workflow**: A (Full Pipeline) - Database schema change + API changes

---

## 1. Executive Summary

### 1.1 Problem Statement

The current a la carte minute purchasing system has several issues:

1. **Hardcoded Pricing**: Price ($0.50/minute) and minimum (10 minutes) are hardcoded in `billing.py:542` and `billing.py:284`
2. **No Bundle Options**: Users can only buy custom quantities, missing opportunity for discounted packages
3. **Redundant Local Storage**: `payment_methods` table duplicates Stripe's payment method storage
4. **Custom Invoice History**: Local `invoices` table duplicates Stripe's invoice storage

### 1.2 Business Requirements

1. **Database-Driven Packages**: Admin can configure 1-3 active minute packages with custom pricing
2. **Package Selection**: Users select from predefined packages (e.g., 30 min/$15, 100 min/$40, 250 min/$87.50)
3. **Stripe Portal Integration**: Use Stripe Customer Portal for payment methods and invoice history
4. **Simplification**: Remove redundant local payment method storage

### 1.3 Solution Overview

1. **NEW TABLE**: `minute_packages` - Admin-configurable minute bundles
2. **NEW ENDPOINTS**:
   - `GET /billing/packages` - List active packages
   - `POST /billing/packages/{id}/checkout` - Create Stripe Checkout session
3. **REMOVE**: Payment method endpoints and table (use Stripe Portal)
4. **REMOVE**: Hardcoded pricing from billing.py
5. **FRONTEND**: Package selection UI on billing page

---

## 2. Database Design

### 2.1 New Table: `minute_packages`

**Purpose**: Store configurable minute bundles for a la carte purchases.

```sql
CREATE TABLE minute_packages (
    package_id SERIAL PRIMARY KEY,

    -- Package Identity
    name VARCHAR(50) NOT NULL UNIQUE,           -- Internal identifier: "starter", "standard", "bulk"
    display_name VARCHAR(100) NOT NULL,         -- UI display: "Starter Pack", "Best Value"
    description TEXT,                           -- Marketing text: "Perfect for trying out"

    -- Pricing Configuration
    minutes INTEGER NOT NULL,                   -- Minutes included: 30, 100, 250
    price_cents INTEGER NOT NULL,               -- Price in cents: 1500, 4000, 8750
    currency VARCHAR(3) NOT NULL DEFAULT 'usd',

    -- UI Indicators
    savings_percent INTEGER,                    -- Optional: 15, 25 (for "Save 25%!" badge)
    is_popular BOOLEAN NOT NULL DEFAULT false,  -- Show "Most Popular" badge

    -- Lifecycle
    expires_months INTEGER NOT NULL DEFAULT 12, -- Purchased minutes expire after N months
    is_active BOOLEAN NOT NULL DEFAULT true,
    sort_order INTEGER NOT NULL DEFAULT 0,      -- Display order (1, 2, 3)

    -- Stripe Integration
    stripe_price_id VARCHAR(100),               -- Optional: Stripe Price ID if pre-created

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Constraints
    CONSTRAINT ck_minute_packages_minutes_positive CHECK (minutes > 0),
    CONSTRAINT ck_minute_packages_price_positive CHECK (price_cents > 0),
    CONSTRAINT ck_minute_packages_expires_positive CHECK (expires_months > 0),
    CONSTRAINT ck_minute_packages_savings_range CHECK (savings_percent IS NULL OR (savings_percent >= 0 AND savings_percent <= 100))
);

-- Index for active packages query (most common query)
CREATE INDEX idx_minute_packages_active ON minute_packages (is_active, sort_order)
    WHERE is_active = true;

-- Table comments
COMMENT ON TABLE minute_packages IS 'F084: Configurable minute bundles for a la carte purchases';
COMMENT ON COLUMN minute_packages.name IS 'Unique internal identifier (lowercase, no spaces)';
COMMENT ON COLUMN minute_packages.display_name IS 'Human-readable name shown in UI';
COMMENT ON COLUMN minute_packages.price_cents IS 'Price in cents (e.g., 1500 = $15.00)';
COMMENT ON COLUMN minute_packages.savings_percent IS 'Optional savings badge (e.g., 20 = "Save 20%")';
COMMENT ON COLUMN minute_packages.is_popular IS 'Show "Most Popular" badge on this package';
COMMENT ON COLUMN minute_packages.expires_months IS 'Purchased minutes expire after N months';
COMMENT ON COLUMN minute_packages.stripe_price_id IS 'Optional Stripe Price ID for recurring use';
```

### 2.2 Seed Data

**File**: `database/seed/015_minute_packages.sql`

```sql
-- F084: Minute packages seed data
-- Idempotent: Uses ON CONFLICT to handle re-runs

INSERT INTO minute_packages (name, display_name, description, minutes, price_cents, savings_percent, is_popular, sort_order, expires_months)
VALUES
    ('starter', '30 Minutes', 'Try it out', 30, 1500, NULL, false, 1, 12),
    ('standard', '100 Minutes', 'Most popular choice', 100, 4000, 20, true, 2, 12),
    ('bulk', '250 Minutes', 'Best value for power users', 250, 8750, 30, false, 3, 12)
ON CONFLICT (name) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    description = EXCLUDED.description,
    minutes = EXCLUDED.minutes,
    price_cents = EXCLUDED.price_cents,
    savings_percent = EXCLUDED.savings_percent,
    is_popular = EXCLUDED.is_popular,
    sort_order = EXCLUDED.sort_order,
    updated_at = NOW();

-- Verify seed data
SELECT package_id, name, display_name, minutes, price_cents,
       CONCAT('$', (price_cents / 100.0)::DECIMAL(10,2)) as price_display,
       savings_percent, is_popular
FROM minute_packages
WHERE is_active = true
ORDER BY sort_order;
```

**Pricing Rationale**:
| Package | Minutes | Price | Per Minute | Savings |
|---------|---------|-------|------------|---------|
| Starter | 30 | $15.00 | $0.50 | Base rate |
| Standard | 100 | $40.00 | $0.40 | 20% savings |
| Bulk | 250 | $87.50 | $0.35 | 30% savings |

### 2.3 Table to DEPRECATE: `payment_methods`

The existing `payment_methods` table will be **deprecated** (not removed) in this release. We mark it as deprecated and stop using it, but retain for data migration if needed.

**Current Location**: Documented in `docs/db_datamodel.md` under "Payment & Subscription"

**Action**:
- Add deprecation comment to table
- Remove from active table count
- Stop all writes to this table
- Remove related endpoints

---

## 3. API Design

### 3.1 New Endpoints

#### GET /api/v1/billing/packages

**Description**: List all active minute packages for purchase.

**Authentication**: Optional (public pricing, but auth adds user context)

**Response** (200 OK):
```json
{
  "packages": [
    {
      "package_id": 1,
      "name": "starter",
      "display_name": "30 Minutes",
      "description": "Try it out",
      "minutes": 30,
      "price_cents": 1500,
      "price_display": "$15.00",
      "currency": "usd",
      "savings_percent": null,
      "is_popular": false,
      "expires_months": 12,
      "sort_order": 1
    },
    {
      "package_id": 2,
      "name": "standard",
      "display_name": "100 Minutes",
      "description": "Most popular choice",
      "minutes": 100,
      "price_cents": 4000,
      "price_display": "$40.00",
      "currency": "usd",
      "savings_percent": 20,
      "is_popular": true,
      "expires_months": 12,
      "sort_order": 2
    },
    {
      "package_id": 3,
      "name": "bulk",
      "display_name": "250 Minutes",
      "description": "Best value for power users",
      "minutes": 250,
      "price_cents": 8750,
      "price_display": "$87.50",
      "currency": "usd",
      "savings_percent": 30,
      "is_popular": false,
      "expires_months": 12,
      "sort_order": 3
    }
  ]
}
```

#### POST /api/v1/billing/packages/{package_id}/checkout

**Description**: Create Stripe Checkout session for package purchase.

**Authentication**: Required

**Path Parameters**:
- `package_id` (integer): ID of the package to purchase

**Request Body**:
```json
{
  "success_url": "https://app.podforger.com/dashboard/settings/billing?success=true",
  "cancel_url": "https://app.podforger.com/dashboard/settings/billing?cancelled=true"
}
```

**Response** (200 OK):
```json
{
  "checkout_url": "https://checkout.stripe.com/c/pay/cs_test_xxx...",
  "session_id": "cs_test_xxx..."
}
```

**Error Responses**:
- 400: Invalid package_id or package not active
- 401: Unauthorized
- 404: Package not found

**Stripe Checkout Session Configuration**:
```python
stripe.checkout.Session.create(
    customer=stripe_customer_id,  # Existing or create new
    mode="payment",               # One-time payment
    line_items=[{
        "price_data": {
            "currency": package.currency,
            "unit_amount": package.price_cents,
            "product_data": {
                "name": f"PodForger - {package.display_name}",
                "description": f"{package.minutes} minutes of audio generation",
            },
        },
        "quantity": 1,
    }],
    success_url=request.success_url,
    cancel_url=request.cancel_url,
    metadata={
        "user_id": str(user.user_id),
        "package_id": str(package.package_id),
        "minutes": str(package.minutes),
        "type": "minute_package",
    },
)
```

### 3.2 Endpoints to REMOVE

| Endpoint | Reason |
|----------|--------|
| `GET /billing/payment-methods` | Use Stripe Portal |
| `POST /billing/payment-methods` | Use Stripe Portal |
| `DELETE /billing/payment-methods/{id}` | Use Stripe Portal |
| `POST /billing/payment-methods/{id}/default` | Use Stripe Portal |
| `POST /billing/minutes/purchase` | Replaced by `/packages/{id}/checkout` |

### 3.3 Endpoint to KEEP

| Endpoint | Purpose |
|----------|---------|
| `POST /billing/portal-session` | Opens Stripe Portal for payment methods & invoices |
| `GET /billing/subscriptions/current` | Get current subscription |
| `POST /billing/subscriptions/create` | Create Pro subscription |
| `POST /billing/subscriptions/cancel` | Cancel subscription |
| `POST /billing/subscriptions/reactivate` | Reactivate canceled subscription |
| `GET /billing/plans` | List subscription plans |
| `GET /billing/invoices` | List invoices (keep for admin/audit) |

### 3.4 Webhook Handler Update

**Endpoint**: `POST /api/v1/webhooks/stripe`

**New Event**: `checkout.session.completed`

When Stripe Checkout completes:
1. Verify webhook signature
2. Check `metadata.type === "minute_package"`
3. Extract `user_id`, `package_id`, `minutes` from metadata
4. Create `usage_record` with `record_type='purchase'`
5. Create `invoice` record for audit trail
6. Log success

```python
@router.post("/webhooks/stripe")
async def handle_stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    event = stripe_service.verify_webhook_signature(payload, sig_header)

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        metadata = session.get("metadata", {})

        if metadata.get("type") == "minute_package":
            await billing_service.process_package_purchase(
                db=db,
                user_id=int(metadata["user_id"]),
                package_id=int(metadata["package_id"]),
                minutes=int(metadata["minutes"]),
                stripe_session_id=session["id"],
                amount_cents=session["amount_total"],
            )

    return {"received": True}
```

---

## 4. Backend Implementation

### 4.1 New Model: MinutePackage

**File**: `backend/app/models/minute_package.py`

```python
"""MinutePackage model for F084 configurable minute bundles."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

if TYPE_CHECKING:
    pass


class MinutePackage(Base):
    """Configurable minute bundles for a la carte purchases."""

    __tablename__ = "minute_packages"

    # Primary key
    package_id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # Package identity
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Pricing
    minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    price_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="usd")

    # UI indicators
    savings_percent: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_popular: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Lifecycle
    expires_months: Mapped[int] = mapped_column(Integer, nullable=False, default=12)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Stripe integration
    stripe_price_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    __table_args__ = (
        CheckConstraint("minutes > 0", name="ck_minute_packages_minutes_positive"),
        CheckConstraint("price_cents > 0", name="ck_minute_packages_price_positive"),
        CheckConstraint("expires_months > 0", name="ck_minute_packages_expires_positive"),
        CheckConstraint(
            "savings_percent IS NULL OR (savings_percent >= 0 AND savings_percent <= 100)",
            name="ck_minute_packages_savings_range"
        ),
        Index("idx_minute_packages_active", "is_active", "sort_order", postgresql_where="is_active = true"),
    )

    def __repr__(self) -> str:
        return f"<MinutePackage {self.name}: {self.minutes} min @ ${self.price_cents/100:.2f}>"

    @property
    def price_per_minute(self) -> float:
        """Calculate price per minute."""
        return self.price_cents / self.minutes / 100

    @property
    def price_display(self) -> str:
        """Format price for display."""
        return f"${self.price_cents / 100:.2f}"
```

### 4.2 New Schemas

**File**: `backend/app/schemas/billing.py` (additions)

```python
# ===================================================================
# Minute Package Schemas (F084)
# ===================================================================

class MinutePackageResponse(BaseModel):
    """Minute package details for frontend display."""
    package_id: int
    name: str
    display_name: str
    description: str | None = None
    minutes: int
    price_cents: int
    price_display: str
    currency: str
    savings_percent: int | None = None
    is_popular: bool
    expires_months: int
    sort_order: int

    model_config = ConfigDict(from_attributes=True)


class MinutePackageListResponse(BaseModel):
    """List of available minute packages."""
    packages: list[MinutePackageResponse]


class PackageCheckoutRequest(BaseModel):
    """Request to create checkout session for package purchase."""
    success_url: str = Field(..., description="URL to redirect after successful payment")
    cancel_url: str = Field(..., description="URL to redirect if payment cancelled")


class PackageCheckoutResponse(BaseModel):
    """Response with Stripe Checkout session URL."""
    checkout_url: str = Field(..., description="Stripe Checkout session URL")
    session_id: str = Field(..., description="Stripe session ID for tracking")
```

### 4.3 New Service: MinutePackageService

**File**: `backend/app/services/minute_package_service.py`

```python
"""MinutePackageService for F084 minute package operations."""

import logging
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.minute_package import MinutePackage
from app.models.usage_record import UsageRecord
from app.models.invoice import Invoice

logger = logging.getLogger(__name__)


class MinutePackageService:
    """Service for minute package operations."""

    async def list_active_packages(self, db: AsyncSession) -> list[MinutePackage]:
        """List all active packages ordered by sort_order."""
        stmt = (
            select(MinutePackage)
            .where(MinutePackage.is_active == True)
            .order_by(MinutePackage.sort_order)
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def get_package_by_id(self, db: AsyncSession, package_id: int) -> MinutePackage | None:
        """Get a package by ID."""
        stmt = select(MinutePackage).where(MinutePackage.package_id == package_id)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def process_purchase(
        self,
        db: AsyncSession,
        user_id: int,
        package: MinutePackage,
        stripe_session_id: str,
        stripe_invoice_id: str | None = None,
    ) -> tuple[UsageRecord, Invoice]:
        """
        Process a completed package purchase.

        Creates usage_record and invoice for the purchase.
        Called by webhook handler after successful Stripe Checkout.
        """
        # Calculate expiration
        expires_at = datetime.utcnow() + timedelta(days=package.expires_months * 30)

        # Create usage record
        usage_record = UsageRecord(
            user_id=user_id,
            record_type="purchase",
            minutes=package.minutes,
            description=f"Package purchase: {package.display_name}",
            expires_at=expires_at,
        )
        db.add(usage_record)

        # Create invoice record for audit trail
        invoice = Invoice(
            user_id=user_id,
            stripe_invoice_id=stripe_invoice_id or stripe_session_id,
            invoice_type="a_la_carte",
            amount_subtotal_cents=package.price_cents,
            amount_tax_cents=0,
            amount_total_cents=package.price_cents,
            currency=package.currency,
            status="paid",
            paid_at=datetime.utcnow(),
        )
        db.add(invoice)

        await db.flush()  # Get IDs

        logger.info(
            f"Processed package purchase: user={user_id}, package={package.name}, "
            f"minutes={package.minutes}, amount=${package.price_cents/100:.2f}"
        )

        return usage_record, invoice
```

### 4.4 API Endpoint Updates

**File**: `backend/app/api/v1/billing.py` (modifications)

```python
# Add imports
from app.models.minute_package import MinutePackage
from app.services.minute_package_service import MinutePackageService
from app.schemas.billing import (
    MinutePackageResponse,
    MinutePackageListResponse,
    PackageCheckoutRequest,
    PackageCheckoutResponse,
)

# Initialize service
minute_package_service = MinutePackageService()

# ===================================================================
# Minute Package Endpoints (F084)
# ===================================================================

@router.get("/packages", response_model=MinutePackageListResponse)
async def list_packages(
    db: AsyncSession = Depends(get_db),
) -> MinutePackageListResponse:
    """
    List all active minute packages.

    Public endpoint - shows available packages for purchase.
    """
    packages = await minute_package_service.list_active_packages(db)
    return MinutePackageListResponse(
        packages=[
            MinutePackageResponse(
                package_id=p.package_id,
                name=p.name,
                display_name=p.display_name,
                description=p.description,
                minutes=p.minutes,
                price_cents=p.price_cents,
                price_display=p.price_display,
                currency=p.currency,
                savings_percent=p.savings_percent,
                is_popular=p.is_popular,
                expires_months=p.expires_months,
                sort_order=p.sort_order,
            )
            for p in packages
        ]
    )


@router.post("/packages/{package_id}/checkout", response_model=PackageCheckoutResponse)
async def create_package_checkout(
    package_id: int,
    request: PackageCheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PackageCheckoutResponse:
    """
    Create Stripe Checkout session for package purchase.

    Redirects user to Stripe Checkout page to complete payment.
    After payment, Stripe webhook credits the minutes to user.
    """
    # Get package
    package = await minute_package_service.get_package_by_id(db, package_id)
    if not package or not package.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Package not found or not active",
        )

    # Get or create Stripe customer
    subscription = await subscription_service.get_user_subscription(db, current_user.user_id)

    if subscription and subscription.stripe_customer_id:
        customer_id = subscription.stripe_customer_id
    else:
        customer = await stripe_service.get_or_create_customer(
            email=current_user.email,
            name=current_user.full_name or current_user.email,
            user_id=current_user.user_id,
        )
        customer_id = customer.id

    try:
        # Create Stripe Checkout session
        session = stripe.checkout.Session.create(
            customer=customer_id,
            mode="payment",
            line_items=[{
                "price_data": {
                    "currency": package.currency,
                    "unit_amount": package.price_cents,
                    "product_data": {
                        "name": f"PodForger - {package.display_name}",
                        "description": f"{package.minutes} minutes of audio generation",
                    },
                },
                "quantity": 1,
            }],
            success_url=request.success_url,
            cancel_url=request.cancel_url,
            metadata={
                "user_id": str(current_user.user_id),
                "package_id": str(package.package_id),
                "minutes": str(package.minutes),
                "type": "minute_package",
            },
        )

        return PackageCheckoutResponse(
            checkout_url=session.url,
            session_id=session.id,
        )

    except stripe.error.StripeError as e:
        logger.error(f"Stripe checkout error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to create checkout session",
        )


# ===================================================================
# REMOVE: Payment Method Endpoints (Use Stripe Portal instead)
# ===================================================================
# DELETE the following endpoints:
# - list_payment_methods
# - add_payment_method
# - remove_payment_method
# - set_default_payment_method

# ===================================================================
# REMOVE: Old Minutes Purchase Endpoint
# ===================================================================
# DELETE: purchase_minutes (replaced by /packages/{id}/checkout)
```

---

## 5. Frontend Implementation

### 5.1 New Components

#### PackageCard Component

**File**: `frontend/components/billing/PackageCard.tsx`

```tsx
'use client';

import { Check, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';

interface PackageCardProps {
  packageId: number;
  name: string;
  displayName: string;
  description?: string;
  minutes: number;
  priceCents: number;
  priceDisplay: string;
  savingsPercent?: number;
  isPopular: boolean;
  expiresMonths: number;
  onPurchase: (packageId: number) => void;
  isLoading: boolean;
}

export function PackageCard({
  packageId,
  displayName,
  description,
  minutes,
  priceDisplay,
  savingsPercent,
  isPopular,
  expiresMonths,
  onPurchase,
  isLoading,
}: PackageCardProps) {
  const pricePerMinute = (parseInt(priceDisplay.replace('$', '')) / minutes * 100).toFixed(0);

  return (
    <div
      className={`relative bg-white dark:bg-gray-800 rounded-lg border-2 p-6 transition-all ${
        isPopular
          ? 'border-primary shadow-lg scale-105'
          : 'border-gray-200 dark:border-gray-700 hover:border-primary/50'
      }`}
    >
      {/* Popular badge */}
      {isPopular && (
        <div className="absolute -top-3 left-1/2 -translate-x-1/2">
          <Badge className="bg-primary text-primary-foreground flex items-center gap-1">
            <Sparkles className="w-3 h-3" />
            Most Popular
          </Badge>
        </div>
      )}

      {/* Savings badge */}
      {savingsPercent && (
        <div className="absolute -top-3 right-4">
          <Badge variant="secondary" className="bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300">
            Save {savingsPercent}%
          </Badge>
        </div>
      )}

      <div className="text-center mb-4 pt-2">
        <h3 className="text-xl font-bold">{displayName}</h3>
        {description && (
          <p className="text-sm text-muted-foreground mt-1">{description}</p>
        )}
      </div>

      <div className="text-center mb-4">
        <span className="text-4xl font-bold">{priceDisplay}</span>
        <p className="text-sm text-muted-foreground mt-1">
          {pricePerMinute}¢ per minute
        </p>
      </div>

      <ul className="space-y-2 mb-6">
        <li className="flex items-center gap-2 text-sm">
          <Check className="w-4 h-4 text-green-500" />
          <span>{minutes} minutes of audio</span>
        </li>
        <li className="flex items-center gap-2 text-sm">
          <Check className="w-4 h-4 text-green-500" />
          <span>Valid for {expiresMonths} months</span>
        </li>
        <li className="flex items-center gap-2 text-sm">
          <Check className="w-4 h-4 text-green-500" />
          <span>Use anytime</span>
        </li>
      </ul>

      <Button
        className="w-full"
        variant={isPopular ? 'default' : 'outline'}
        onClick={() => onPurchase(packageId)}
        disabled={isLoading}
      >
        {isLoading ? 'Processing...' : 'Buy Now'}
      </Button>
    </div>
  );
}
```

#### PackageSelector Component

**File**: `frontend/components/billing/PackageSelector.tsx`

```tsx
'use client';

import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { PackageCard } from './PackageCard';
import { billingApi } from '@/lib/api/billing';
import { Skeleton } from '@/components/ui/skeleton';
import { toast } from 'sonner';

export function PackageSelector() {
  const [loadingPackageId, setLoadingPackageId] = useState<number | null>(null);

  const { data, isLoading, error } = useQuery({
    queryKey: ['packages'],
    queryFn: () => billingApi.getPackages(),
  });

  const checkoutMutation = useMutation({
    mutationFn: (packageId: number) =>
      billingApi.createPackageCheckout(packageId, {
        success_url: `${window.location.origin}/dashboard/settings/billing?success=true`,
        cancel_url: `${window.location.origin}/dashboard/settings/billing?cancelled=true`,
      }),
    onSuccess: (data) => {
      // Redirect to Stripe Checkout
      window.location.href = data.checkout_url;
    },
    onError: (error: Error) => {
      toast.error('Failed to start checkout', {
        description: error.message,
      });
      setLoadingPackageId(null);
    },
  });

  const handlePurchase = (packageId: number) => {
    setLoadingPackageId(packageId);
    checkoutMutation.mutate(packageId);
  };

  if (isLoading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {[1, 2, 3].map((i) => (
          <Skeleton key={i} className="h-80 rounded-lg" />
        ))}
      </div>
    );
  }

  if (error || !data?.packages) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        Failed to load packages. Please try again.
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
      {data.packages.map((pkg) => (
        <PackageCard
          key={pkg.package_id}
          packageId={pkg.package_id}
          name={pkg.name}
          displayName={pkg.display_name}
          description={pkg.description}
          minutes={pkg.minutes}
          priceCents={pkg.price_cents}
          priceDisplay={pkg.price_display}
          savingsPercent={pkg.savings_percent}
          isPopular={pkg.is_popular}
          expiresMonths={pkg.expires_months}
          onPurchase={handlePurchase}
          isLoading={loadingPackageId === pkg.package_id}
        />
      ))}
    </div>
  );
}
```

### 5.2 Updated Billing Page

**File**: `frontend/app/(dashboard)/dashboard/settings/billing/page.tsx`

Key changes:
1. Add PackageSelector component
2. Add "Manage Billing" button for Stripe Portal
3. Show current credit balance
4. Handle success/cancelled query params from Stripe

### 5.3 API Client Updates

**File**: `frontend/lib/api/billing.ts` (additions)

```typescript
// Add to billingApi object

/**
 * Get all active minute packages
 * GET /billing/packages
 */
getPackages: async (): Promise<MinutePackageListResponse> => {
  return apiClient<MinutePackageListResponse>('/billing/packages', {
    method: 'GET',
  });
},

/**
 * Create checkout session for package purchase
 * POST /billing/packages/{package_id}/checkout
 */
createPackageCheckout: async (
  packageId: number,
  data: PackageCheckoutRequest
): Promise<PackageCheckoutResponse> => {
  return apiClient<PackageCheckoutResponse>(
    `/billing/packages/${packageId}/checkout`,
    {
      method: 'POST',
      body: JSON.stringify(data),
    }
  );
},
```

### 5.4 TypeScript Types

**File**: `frontend/src/types/billing.ts` (additions)

```typescript
// Minute Package Types (F084)

export interface MinutePackage {
  package_id: number;
  name: string;
  display_name: string;
  description: string | null;
  minutes: number;
  price_cents: number;
  price_display: string;
  currency: string;
  savings_percent: number | null;
  is_popular: boolean;
  expires_months: number;
  sort_order: number;
}

export interface MinutePackageListResponse {
  packages: MinutePackage[];
}

export interface PackageCheckoutRequest {
  success_url: string;
  cancel_url: string;
}

export interface PackageCheckoutResponse {
  checkout_url: string;
  session_id: string;
}
```

---

## 6. Testing Requirements

### 6.1 Unit Tests (Backend)

**File**: `backend/tests/unit/models/test_minute_package.py`

```python
"""Unit tests for MinutePackage model."""

import pytest
from app.models.minute_package import MinutePackage


class TestMinutePackageModel:
    """Test MinutePackage model properties and methods."""

    def test_price_per_minute(self):
        """Test price_per_minute calculation."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=100,
            price_cents=4000,
        )
        assert package.price_per_minute == 0.40

    def test_price_display(self):
        """Test price_display formatting."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=30,
            price_cents=1500,
        )
        assert package.price_display == "$15.00"

    def test_repr(self):
        """Test string representation."""
        package = MinutePackage(
            name="starter",
            display_name="Starter",
            minutes=30,
            price_cents=1500,
        )
        assert "starter" in repr(package)
        assert "30 min" in repr(package)
```

**File**: `backend/tests/unit/services/test_minute_package_service.py`

```python
"""Unit tests for MinutePackageService."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime

from app.services.minute_package_service import MinutePackageService
from app.models.minute_package import MinutePackage


class TestMinutePackageService:
    """Test MinutePackageService methods."""

    @pytest.fixture
    def service(self):
        return MinutePackageService()

    @pytest.fixture
    def mock_db(self):
        return AsyncMock()

    @pytest.fixture
    def sample_package(self):
        package = MinutePackage(
            package_id=1,
            name="starter",
            display_name="30 Minutes",
            minutes=30,
            price_cents=1500,
            currency="usd",
            expires_months=12,
            is_active=True,
            is_popular=False,
            sort_order=1,
        )
        return package

    async def test_list_active_packages_empty(self, service, mock_db):
        """Test listing packages when none exist."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db.execute.return_value = mock_result

        packages = await service.list_active_packages(mock_db)
        assert packages == []

    async def test_list_active_packages(self, service, mock_db, sample_package):
        """Test listing active packages."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_package]
        mock_db.execute.return_value = mock_result

        packages = await service.list_active_packages(mock_db)
        assert len(packages) == 1
        assert packages[0].name == "starter"

    async def test_get_package_by_id_found(self, service, mock_db, sample_package):
        """Test getting package by ID when found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_package
        mock_db.execute.return_value = mock_result

        package = await service.get_package_by_id(mock_db, 1)
        assert package is not None
        assert package.package_id == 1

    async def test_get_package_by_id_not_found(self, service, mock_db):
        """Test getting package by ID when not found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        package = await service.get_package_by_id(mock_db, 999)
        assert package is None
```

### 6.2 Integration Tests (Backend)

**File**: `backend/tests/integration/api/test_billing_packages_api.py`

```python
"""Integration tests for billing packages API endpoints."""

import pytest
from httpx import AsyncClient

from app.models.minute_package import MinutePackage


class TestPackagesEndpoints:
    """Test /billing/packages endpoints."""

    @pytest.fixture(autouse=True)
    async def setup_packages(self, db_session):
        """Create test packages."""
        packages = [
            MinutePackage(
                name="starter",
                display_name="30 Minutes",
                description="Try it out",
                minutes=30,
                price_cents=1500,
                currency="usd",
                is_popular=False,
                expires_months=12,
                is_active=True,
                sort_order=1,
            ),
            MinutePackage(
                name="standard",
                display_name="100 Minutes",
                description="Most popular",
                minutes=100,
                price_cents=4000,
                currency="usd",
                savings_percent=20,
                is_popular=True,
                expires_months=12,
                is_active=True,
                sort_order=2,
            ),
        ]
        for pkg in packages:
            db_session.add(pkg)
        await db_session.commit()

    async def test_list_packages(self, client: AsyncClient):
        """Test GET /billing/packages returns active packages."""
        response = await client.get("/api/v1/billing/packages")

        assert response.status_code == 200
        data = response.json()
        assert "packages" in data
        assert len(data["packages"]) == 2

        # Verify ordering
        assert data["packages"][0]["name"] == "starter"
        assert data["packages"][1]["name"] == "standard"

        # Verify popular flag
        assert data["packages"][1]["is_popular"] is True

    async def test_list_packages_excludes_inactive(self, client: AsyncClient, db_session):
        """Test that inactive packages are not returned."""
        # Add inactive package
        inactive = MinutePackage(
            name="inactive",
            display_name="Inactive",
            minutes=50,
            price_cents=2500,
            is_active=False,
            sort_order=99,
        )
        db_session.add(inactive)
        await db_session.commit()

        response = await client.get("/api/v1/billing/packages")

        assert response.status_code == 200
        data = response.json()
        assert all(pkg["name"] != "inactive" for pkg in data["packages"])

    async def test_package_checkout_requires_auth(self, client: AsyncClient):
        """Test POST /billing/packages/{id}/checkout requires authentication."""
        response = await client.post(
            "/api/v1/billing/packages/1/checkout",
            json={
                "success_url": "http://test.com/success",
                "cancel_url": "http://test.com/cancel",
            }
        )

        assert response.status_code == 401

    async def test_package_checkout_not_found(
        self, authenticated_client: AsyncClient
    ):
        """Test checkout with invalid package ID."""
        response = await authenticated_client.post(
            "/api/v1/billing/packages/999/checkout",
            json={
                "success_url": "http://test.com/success",
                "cancel_url": "http://test.com/cancel",
            }
        )

        assert response.status_code == 404
```

### 6.3 Frontend Tests

**File**: `frontend/tests/unit/components/billing/PackageCard.test.tsx`

```tsx
import { render, screen, fireEvent } from '@testing-library/react';
import { PackageCard } from '@/components/billing/PackageCard';

describe('PackageCard', () => {
  const defaultProps = {
    packageId: 1,
    name: 'starter',
    displayName: '30 Minutes',
    description: 'Try it out',
    minutes: 30,
    priceCents: 1500,
    priceDisplay: '$15.00',
    savingsPercent: null,
    isPopular: false,
    expiresMonths: 12,
    onPurchase: jest.fn(),
    isLoading: false,
  };

  it('renders package details correctly', () => {
    render(<PackageCard {...defaultProps} />);

    expect(screen.getByText('30 Minutes')).toBeInTheDocument();
    expect(screen.getByText('Try it out')).toBeInTheDocument();
    expect(screen.getByText('$15.00')).toBeInTheDocument();
    expect(screen.getByText('30 minutes of audio')).toBeInTheDocument();
  });

  it('shows popular badge when isPopular is true', () => {
    render(<PackageCard {...defaultProps} isPopular={true} />);

    expect(screen.getByText('Most Popular')).toBeInTheDocument();
  });

  it('shows savings badge when savingsPercent is set', () => {
    render(<PackageCard {...defaultProps} savingsPercent={20} />);

    expect(screen.getByText('Save 20%')).toBeInTheDocument();
  });

  it('calls onPurchase when buy button clicked', () => {
    const onPurchase = jest.fn();
    render(<PackageCard {...defaultProps} onPurchase={onPurchase} />);

    fireEvent.click(screen.getByText('Buy Now'));

    expect(onPurchase).toHaveBeenCalledWith(1);
  });

  it('disables button when loading', () => {
    render(<PackageCard {...defaultProps} isLoading={true} />);

    expect(screen.getByText('Processing...')).toBeInTheDocument();
    expect(screen.getByRole('button')).toBeDisabled();
  });
});
```

---

## 7. Migration Plan

### 7.1 Alembic Migration

**File**: `backend/alembic/versions/2025_12_06_1400_f084_minute_packages.py`

```python
"""F084: Add minute_packages table and deprecate payment_methods

Revision ID: f084_minute_packages
Revises: [FIND_LATEST_REVISION]
Create Date: 2025-12-06
"""
from alembic import op
import sqlalchemy as sa

revision = 'f084_minute_packages'
down_revision = '[REPLACE_WITH_LATEST]'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create minute_packages table
    op.create_table(
        'minute_packages',
        sa.Column('package_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(50), nullable=False),
        sa.Column('display_name', sa.String(100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('minutes', sa.Integer(), nullable=False),
        sa.Column('price_cents', sa.Integer(), nullable=False),
        sa.Column('currency', sa.String(3), nullable=False, server_default='usd'),
        sa.Column('savings_percent', sa.Integer(), nullable=True),
        sa.Column('is_popular', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('expires_months', sa.Integer(), nullable=False, server_default='12'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('stripe_price_id', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True),
                  server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('package_id'),
        sa.UniqueConstraint('name'),
        sa.CheckConstraint('minutes > 0', name='ck_minute_packages_minutes_positive'),
        sa.CheckConstraint('price_cents > 0', name='ck_minute_packages_price_positive'),
        sa.CheckConstraint('expires_months > 0', name='ck_minute_packages_expires_positive'),
        sa.CheckConstraint(
            'savings_percent IS NULL OR (savings_percent >= 0 AND savings_percent <= 100)',
            name='ck_minute_packages_savings_range'
        ),
    )

    # Create partial index for active packages
    op.create_index(
        'idx_minute_packages_active',
        'minute_packages',
        ['is_active', 'sort_order'],
        postgresql_where=sa.text('is_active = true')
    )

    # Insert default packages
    op.execute("""
        INSERT INTO minute_packages (name, display_name, description, minutes, price_cents, savings_percent, is_popular, sort_order)
        VALUES
            ('starter', '30 Minutes', 'Try it out', 30, 1500, NULL, false, 1),
            ('standard', '100 Minutes', 'Most popular choice', 100, 4000, 20, true, 2),
            ('bulk', '250 Minutes', 'Best value for power users', 250, 8750, 30, false, 3)
    """)

    # Add deprecation comment to payment_methods table
    op.execute("""
        COMMENT ON TABLE payment_methods IS
        'DEPRECATED (F084): Use Stripe Customer Portal for payment methods. Table retained for historical data.';
    """)


def downgrade() -> None:
    # Remove deprecation comment
    op.execute("COMMENT ON TABLE payment_methods IS NULL;")

    # Drop minute_packages table
    op.drop_index('idx_minute_packages_active', 'minute_packages')
    op.drop_table('minute_packages')
```

### 7.2 Documentation Updates Required

1. **`docs/db_datamodel.md`**:
   - Add `minute_packages` table documentation
   - Update table count (56 → 57)
   - Mark `payment_methods` as DEPRECATED

2. **`docs/api-design.md`**:
   - Add `GET /billing/packages`
   - Add `POST /billing/packages/{id}/checkout`
   - Mark payment method endpoints as DEPRECATED

---

## 8. Rollback Procedure

### 8.1 Database Rollback

```bash
# Rollback migration
cd backend && alembic downgrade -1

# Verify rollback
alembic current
```

### 8.2 Code Rollback

```bash
# Revert to previous commit
git revert HEAD
```

### 8.3 Stripe Considerations

- Stripe Checkout sessions expire automatically (24 hours)
- No cleanup needed for failed/abandoned sessions
- Existing subscriptions unaffected

---

## 9. Acceptance Criteria

### 9.1 Functional Requirements

- [ ] Admin can configure minute packages via database
- [ ] Users see available packages on billing page
- [ ] Users can purchase packages via Stripe Checkout
- [ ] Purchased minutes are credited after successful payment
- [ ] Stripe webhook properly processes `checkout.session.completed`
- [ ] Users can access Stripe Portal for payment methods/invoices

### 9.2 Technical Requirements

- [ ] Alembic migration created and tested (up + down)
- [ ] `docs/db_datamodel.md` updated with `minute_packages` table
- [ ] `docs/api-design.md` updated with new endpoints
- [ ] Unit tests: 85%+ coverage for new code
- [ ] Integration tests: All API endpoints tested
- [ ] Frontend tests: Component tests for PackageCard, PackageSelector
- [ ] Payment method endpoints removed (or deprecated)
- [ ] Old `POST /billing/minutes/purchase` removed

### 9.3 Non-Functional Requirements

- [ ] API response time < 500ms for package listing
- [ ] Stripe Checkout redirect < 2 seconds
- [ ] No sensitive data logged
- [ ] Webhook idempotent (handles retries)

---

## 10. References

- **F047**: Original Stripe integration
- **F049**: Usage tracking system
- **F081**: Credit consumption priority
- **Stripe Checkout Docs**: https://stripe.com/docs/checkout/quickstart
- **Stripe Customer Portal**: https://stripe.com/docs/customer-management/portal-deep-links

---

**Document Version**: 1.0
**Workflow**: A (Full Pipeline)
**Estimated Effort**: 6-8 hours
