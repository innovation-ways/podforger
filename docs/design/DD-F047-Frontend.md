# F047: Stripe Integration - Frontend Design

**Feature**: F047 Stripe Integration
**Document Type**: Frontend UI & UX Specification
**Target Audience**: Frontend Implementation Agent
**Status**: Design Phase
**Created**: 2025-11-18

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Pages](#pages)
4. [Components](#components)
5. [API Integration](#api-integration)
6. [State Management](#state-management)
7. [User Flows](#user-flows)
8. [Forms](#forms)
9. [Accessibility](#accessibility)
10. [Testing](#testing)

---

## Overview

The frontend implementation provides:
- **4 main pages**: Billing overview, upgrade flow, invoices, usage dashboard
- **10+ reusable components**: Plan selector, payment form, invoice list, etc.
- **Stripe Elements integration** for PCI-compliant payment collection
- **TanStack Query** for server state management
- **Responsive design** (mobile-first)
- **WCAG 2.1 AA accessibility**

### Technology Stack

- **Framework**: Next.js 16 (App Router)
- **UI Library**: React 19, shadcn/ui, Tailwind CSS 4
- **State Management**: TanStack Query v5
- **Forms**: React Hook Form with Zod validation
- **Stripe**: `@stripe/stripe-js`, `@stripe/react-stripe-js`
- **Testing**: Playwright for E2E tests

---

## Architecture

### File Structure

```
frontend/
├── app/
│   └── (dashboard)/
│       └── billing/
│           ├── page.tsx                  # Main billing page
│           ├── upgrade/
│           │   └── page.tsx              # Upgrade flow
│           ├── invoices/
│           │   └── page.tsx              # Invoice history
│           └── usage/
│               └── page.tsx              # Usage dashboard (F049 integration)
├── components/
│   └── billing/
│       ├── SubscriptionCard.tsx          # Current subscription display
│       ├── PlanSelector.tsx              # Tier comparison and selection
│       ├── StripePaymentForm.tsx         # Payment method collection
│       ├── InvoiceList.tsx               # Invoice history table
│       ├── InvoiceRow.tsx                # Single invoice row
│       ├── UsageDashboard.tsx            # Minutes consumed/remaining
│       ├── MinutePurchaseModal.tsx       # A la carte purchase dialog
│       ├── CancelSubscriptionDialog.tsx  # Cancellation confirmation
│       └── PaymentMethodCard.tsx         # Payment method display
├── lib/
│   └── api/
│       └── billing.ts                    # API client functions
├── hooks/
│   └── useBilling.ts                     # Custom React hooks
└── types/
    └── billing.ts                        # TypeScript types
```

---

## Pages

### 1. /billing (Main Billing Page)

**Purpose**: Billing overview with current subscription and quick actions

**Layout**:
```
┌─────────────────────────────────────────────────────────────┐
│ Billing                                              Settings│
├─────────────────────────────────────────────────────────────┤
│                                                              │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Current Plan: Pro Tier                    $20.00/month  │ │
│ │ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ │ │
│ │ 60 minutes per month                                    │ │
│ │ Next billing: Feb 15, 2025                              │ │
│ │                                                         │ │
│ │ [Manage Billing] [Cancel Subscription]                 │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                              │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Usage This Month                                        │ │
│ │ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ │ │
│ │ ████████████░░░░░░░░░░░░░░░  45 / 60 minutes (75%)    │ │
│ │                                                         │ │
│ │ [Buy More Minutes]                                      │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                              │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Recent Invoices                          [View All]     │ │
│ │ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ │ │
│ │ Jan 15, 2025    Pro Subscription    $20.00    [PDF]    │ │
│ │ Dec 15, 2024    Pro Subscription    $20.00    [PDF]    │ │
│ │ Nov 20, 2024    60 Minutes          $30.00    [PDF]    │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                              │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Payment Method                                          │ │
│ │ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ │ │
│ │ [VISA] •••• 4242    Expires 12/2025                    │ │
│ │                                                         │ │
│ │ [Update Payment Method]                                 │ │
│ └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

**Components**:
- `SubscriptionCard` - Current subscription details
- `UsageDashboard` - Minutes consumed/remaining
- `InvoiceList` - Recent 3 invoices with "View All" link
- `PaymentMethodCard` - Default payment method display

**Data Fetching**:
```typescript
'use client'

export default function BillingPage() {
  const { data: subscription } = useQuery({
    queryKey: ['subscription'],
    queryFn: api.billing.getCurrentSubscription
  })

  const { data: invoices } = useQuery({
    queryKey: ['invoices', { limit: 3 }],
    queryFn: () => api.billing.getInvoices({ limit: 3 })
  })

  // ...render
}
```

---

### 2. /billing/upgrade (Upgrade Flow)

**Purpose**: Upgrade from Free to Pro with payment method collection

**Step 1: Plan Selection**
```
┌─────────────────────────────────────────────────────────────┐
│ Choose Your Plan                                            │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│ ┌────────────────────┐    ┌────────────────────┐           │
│ │ Free Tier          │    │ Pro Tier     ★     │           │
│ │                    │    │                    │           │
│ │ $0/month           │    │ $20/month          │           │
│ │                    │    │                    │           │
│ │ ✓ 10 minutes/month │    │ ✓ 60 minutes/month │           │
│ │ ✓ Basic features   │    │ ✓ Priority support │           │
│ │                    │    │ ✓ Advanced features│           │
│ │                    │    │                    │           │
│ │ [Current Plan]     │    │ [Upgrade Now]      │           │
│ └────────────────────┘    └────────────────────┘           │
└─────────────────────────────────────────────────────────────┘
```

**Step 2: Payment Method**
```
┌─────────────────────────────────────────────────────────────┐
│ Add Payment Method                                          │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│ Upgrading to: Pro Tier ($20.00/month)                      │
│                                                              │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Card Information                                        │ │
│ │                                                         │ │
│ │ ┌─────────────────────────────────────────────────────┐ │ │
│ │ │ 4242 4242 4242 4242  [VISA]                         │ │ │
│ │ └─────────────────────────────────────────────────────┘ │ │
│ │                                                         │ │
│ │ ┌────────────────┐  ┌───────────────────────────────┐  │ │
│ │ │ 12 / 25        │  │ 123                           │  │ │
│ │ └────────────────┘  └───────────────────────────────┘  │ │
│ │                                                         │ │
│ │ [Stripe Elements Component - Secure, PCI Compliant]    │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                              │
│ □ Save payment method for future use                        │
│                                                              │
│ By continuing, you agree to our Terms of Service            │
│                                                              │
│ [Back]  [Confirm & Subscribe]                               │
└─────────────────────────────────────────────────────────────┘
```

**Step 3: Confirmation**
```
┌─────────────────────────────────────────────────────────────┐
│ ✓ Subscription Activated!                                   │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│ Welcome to Pro Tier! Your subscription is now active.       │
│                                                              │
│ • 60 minutes per month                                      │
│ • Next billing: Feb 18, 2025                                │
│ • Receipt sent to your email                                │
│                                                              │
│ [Go to Dashboard]  [View Invoice]                           │
└─────────────────────────────────────────────────────────────┘
```

**Components**:
- `PlanSelector` - Tier comparison cards
- `StripePaymentForm` - Stripe Elements integration
- `ConfirmationMessage` - Success state with next actions

**Implementation**:
```typescript
'use client'

import { Elements, PaymentElement, useStripe, useElements } from '@stripe/react-stripe-js'
import { loadStripe } from '@stripe/stripe-js'

const stripePromise = loadStripe(process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY!)

export default function UpgradePage() {
  const [step, setStep] = useState<'plan' | 'payment' | 'confirmation'>('plan')
  const [selectedPlan, setSelectedPlan] = useState<Plan | null>(null)

  return (
    <div>
      {step === 'plan' && (
        <PlanSelector
          onSelectPlan={(plan) => {
            setSelectedPlan(plan)
            setStep('payment')
          }}
        />
      )}

      {step === 'payment' && (
        <Elements stripe={stripePromise}>
          <StripePaymentForm
            plan={selectedPlan!}
            onSuccess={() => setStep('confirmation')}
            onBack={() => setStep('plan')}
          />
        </Elements>
      )}

      {step === 'confirmation' && (
        <ConfirmationMessage />
      )}
    </div>
  )
}
```

---

### 3. /billing/invoices (Invoice History)

**Purpose**: Full invoice history with filtering and PDF downloads

**Layout**:
```
┌─────────────────────────────────────────────────────────────┐
│ Invoices                                                    │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│ Filter: [All] [Paid] [Open] [Void]    Search: [____]       │
│                                                              │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Date         Description         Amount    Status   Actions│ │
│ ├─────────────────────────────────────────────────────────┤ │
│ │ Jan 15, 2025 Pro Subscription   $20.00    Paid     [PDF]│ │
│ │ Dec 15, 2024 Pro Subscription   $20.00    Paid     [PDF]│ │
│ │ Nov 20, 2024 60 Minutes         $30.00    Paid     [PDF]│ │
│ │ Nov 15, 2024 Pro Subscription   $20.00    Paid     [PDF]│ │
│ │ Oct 15, 2024 Pro Subscription   $20.00    Paid     [PDF]│ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                              │
│ [← Previous]  Page 1 of 3  [Next →]                         │
└─────────────────────────────────────────────────────────────┘
```

**Components**:
- `InvoiceList` - Table with sorting and filtering
- `InvoiceRow` - Single row with PDF download
- `Pagination` - Page navigation

**Implementation**:
```typescript
'use client'

export default function InvoicesPage() {
  const [filter, setFilter] = useState<'all' | 'paid' | 'open' | 'void'>('all')
  const [page, setPage] = useState(0)
  const limit = 20

  const { data: invoices } = useQuery({
    queryKey: ['invoices', { status: filter === 'all' ? undefined : filter, limit, offset: page * limit }],
    queryFn: () => api.billing.getInvoices({
      status: filter === 'all' ? undefined : filter,
      limit,
      offset: page * limit
    })
  })

  const handleDownloadPDF = async (invoiceId: string) => {
    const invoice = await api.billing.getInvoice(invoiceId)
    window.open(invoice.pdf_url, '_blank')
  }

  return (
    <div>
      <InvoiceFilter value={filter} onChange={setFilter} />
      <InvoiceList invoices={invoices?.invoices} onDownloadPDF={handleDownloadPDF} />
      <Pagination
        currentPage={page}
        totalPages={Math.ceil((invoices?.total || 0) / limit)}
        onPageChange={setPage}
      />
    </div>
  )
}
```

---

### 4. /billing/usage (Usage Dashboard)

**Purpose**: Visualize minute consumption (F049 integration)

**Layout**:
```
┌─────────────────────────────────────────────────────────────┐
│ Usage Dashboard                                             │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Current Billing Period: Jan 15 - Feb 15, 2025          │ │
│ │ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ │ │
│ │                                                         │ │
│ │ Monthly Quota:  45 / 60 minutes (75%)                  │ │
│ │ ████████████████████████░░░░░░░░░░░░░░░░               │ │
│ │                                                         │ │
│ │ A La Carte:     120 minutes available                  │ │
│ │ Expires:        Nov 20, 2025 (60 min)                  │ │
│ │                 Dec 10, 2025 (60 min)                  │ │
│ │                                                         │ │
│ │ Total Available: 135 minutes                           │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                              │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Recent Usage                                            │ │
│ │ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ │ │
│ │ Jan 18  Episode: "Tech News"        -15 minutes        │ │
│ │ Jan 17  Episode: "Daily Digest"     -8 minutes         │ │
│ │ Jan 16  Episode: "Market Update"    -12 minutes        │ │
│ │ Jan 15  Purchased 60 minutes        +60 minutes        │ │
│ │ Jan 15  Monthly quota granted       +60 minutes        │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                              │
│ [Buy More Minutes]  [Download Usage Report]                 │
└─────────────────────────────────────────────────────────────┘
```

**Components**:
- `UsageDashboard` - Progress bar and statistics
- `UsageHistoryTable` - Recent consumption entries
- `MinutePurchaseModal` - Quick purchase dialog

**Note**: Usage calculation is handled by F049, this page only displays the data.

---

## Components

### 1. SubscriptionCard

**Purpose**: Display current subscription with quick actions

**Props**:
```typescript
interface SubscriptionCardProps {
  subscription: Subscription
  onManageBilling: () => void
  onCancelSubscription: () => void
}
```

**Implementation**:
```typescript
export function SubscriptionCard({ subscription, onManageBilling, onCancelSubscription }: SubscriptionCardProps) {
  const { plan, current_period_end, cancel_at_period_end, effective_price_cents } = subscription

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          <span>Current Plan: {plan.display_name}</span>
          <Badge variant={subscription.tier === 'pro' ? 'default' : 'secondary'}>
            {subscription.tier.toUpperCase()}
          </Badge>
        </CardTitle>
        <CardDescription>
          ${(effective_price_cents / 100).toFixed(2)}/month
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-2">
          <div className="flex items-center gap-2">
            <Clock className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm">{plan.monthly_minutes} minutes per month</span>
          </div>
          <div className="flex items-center gap-2">
            <Calendar className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm">
              {cancel_at_period_end
                ? `Expires ${format(new Date(current_period_end), 'MMM dd, yyyy')}`
                : `Next billing: ${format(new Date(current_period_end), 'MMM dd, yyyy')}`}
            </span>
          </div>
        </div>
      </CardContent>
      <CardFooter className="flex gap-2">
        <Button onClick={onManageBilling} variant="outline">
          Manage Billing
        </Button>
        {subscription.tier === 'pro' && !cancel_at_period_end && (
          <Button onClick={onCancelSubscription} variant="ghost">
            Cancel Subscription
          </Button>
        )}
      </CardFooter>
    </Card>
  )
}
```

---

### 2. PlanSelector

**Purpose**: Tier comparison for upgrade flow

**Props**:
```typescript
interface PlanSelectorProps {
  plans: SubscriptionPlan[]
  currentTier: 'free' | 'pro'
  onSelectPlan: (plan: SubscriptionPlan) => void
}
```

**Implementation**:
```typescript
export function PlanSelector({ plans, currentTier, onSelectPlan }: PlanSelectorProps) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
      {plans.map((plan) => (
        <Card key={plan.plan_id} className={cn(
          "relative",
          plan.name === 'pro' && "border-primary"
        )}>
          {plan.name === 'pro' && (
            <div className="absolute -top-3 left-1/2 -translate-x-1/2">
              <Badge className="bg-primary">Recommended</Badge>
            </div>
          )}
          <CardHeader>
            <CardTitle>{plan.display_name}</CardTitle>
            <CardDescription>
              <span className="text-3xl font-bold">
                ${(plan.price_cents / 100).toFixed(0)}
              </span>
              <span className="text-muted-foreground">/month</span>
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="space-y-2">
              <li className="flex items-center gap-2">
                <Check className="h-4 w-4 text-primary" />
                <span>{plan.monthly_minutes} minutes/month</span>
              </li>
              {plan.name === 'pro' && (
                <>
                  <li className="flex items-center gap-2">
                    <Check className="h-4 w-4 text-primary" />
                    <span>Priority support</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <Check className="h-4 w-4 text-primary" />
                    <span>Advanced features</span>
                  </li>
                </>
              )}
            </ul>
          </CardContent>
          <CardFooter>
            {currentTier === plan.name ? (
              <Button disabled className="w-full">Current Plan</Button>
            ) : (
              <Button onClick={() => onSelectPlan(plan)} className="w-full">
                {plan.name === 'pro' ? 'Upgrade Now' : 'Downgrade'}
              </Button>
            )}
          </CardFooter>
        </Card>
      ))}
    </div>
  )
}
```

---

### 3. StripePaymentForm

**Purpose**: PCI-compliant payment method collection

**Props**:
```typescript
interface StripePaymentFormProps {
  plan: SubscriptionPlan
  onSuccess: () => void
  onBack: () => void
}
```

**Implementation**:
```typescript
import { PaymentElement, useStripe, useElements } from '@stripe/react-stripe-js'

export function StripePaymentForm({ plan, onSuccess, onBack }: StripePaymentFormProps) {
  const stripe = useStripe()
  const elements = useElements()
  const [isProcessing, setIsProcessing] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!stripe || !elements) {
      return
    }

    setIsProcessing(true)
    setErrorMessage(null)

    try {
      // 1. Create payment method
      const { error: submitError, paymentMethod } = await stripe.createPaymentMethod({
        elements
      })

      if (submitError) {
        setErrorMessage(submitError.message || 'An error occurred')
        setIsProcessing(false)
        return
      }

      // 2. Create subscription via API
      const subscription = await api.billing.createSubscription({
        plan_id: plan.plan_id,
        payment_method_id: paymentMethod!.id
      })

      // 3. Handle 3D Secure if needed
      if (subscription.status === 'incomplete') {
        const { error: confirmError } = await stripe.confirmCardPayment(
          subscription.client_secret!
        )

        if (confirmError) {
          setErrorMessage(confirmError.message || 'Payment failed')
          setIsProcessing(false)
          return
        }
      }

      // Success!
      onSuccess()
    } catch (error: any) {
      setErrorMessage(error.message || 'An unexpected error occurred')
    } finally {
      setIsProcessing(false)
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <Card>
        <CardHeader>
          <CardTitle>Add Payment Method</CardTitle>
          <CardDescription>
            Upgrading to: {plan.display_name} (${(plan.price_cents / 100).toFixed(2)}/month)
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <PaymentElement />

          {errorMessage && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertTitle>Payment Failed</AlertTitle>
              <AlertDescription>{errorMessage}</AlertDescription>
            </Alert>
          )}

          <p className="text-xs text-muted-foreground">
            By continuing, you agree to our Terms of Service and Privacy Policy.
          </p>
        </CardContent>
        <CardFooter className="flex gap-2">
          <Button type="button" variant="outline" onClick={onBack} disabled={isProcessing}>
            Back
          </Button>
          <Button type="submit" disabled={!stripe || isProcessing} className="flex-1">
            {isProcessing ? 'Processing...' : 'Confirm & Subscribe'}
          </Button>
        </CardFooter>
      </Card>
    </form>
  )
}
```

---

### 4. InvoiceList

**Purpose**: Table of invoices with actions

**Props**:
```typescript
interface InvoiceListProps {
  invoices: Invoice[]
  onDownloadPDF: (invoiceId: string) => void
}
```

**Implementation**:
```typescript
export function InvoiceList({ invoices, onDownloadPDF }: InvoiceListProps) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Date</TableHead>
          <TableHead>Description</TableHead>
          <TableHead className="text-right">Amount</TableHead>
          <TableHead>Status</TableHead>
          <TableHead className="text-right">Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {invoices.map((invoice) => (
          <InvoiceRow key={invoice.invoice_id} invoice={invoice} onDownloadPDF={onDownloadPDF} />
        ))}
      </TableBody>
    </Table>
  )
}

function InvoiceRow({ invoice, onDownloadPDF }: { invoice: Invoice, onDownloadPDF: (id: string) => void }) {
  return (
    <TableRow>
      <TableCell>{format(new Date(invoice.created_at), 'MMM dd, yyyy')}</TableCell>
      <TableCell>
        {invoice.invoice_type === 'subscription' ? 'Pro Subscription' : `${invoice.minutes} Minutes`}
      </TableCell>
      <TableCell className="text-right">
        ${(invoice.amount_total_cents / 100).toFixed(2)} {invoice.currency}
      </TableCell>
      <TableCell>
        <Badge variant={invoice.status === 'paid' ? 'default' : 'secondary'}>
          {invoice.status}
        </Badge>
      </TableCell>
      <TableCell className="text-right">
        <Button variant="ghost" size="sm" onClick={() => onDownloadPDF(invoice.invoice_id)}>
          <FileText className="h-4 w-4" />
        </Button>
      </TableCell>
    </TableRow>
  )
}
```

---

### 5. MinutePurchaseModal

**Purpose**: Quick a la carte minute purchase

**Props**:
```typescript
interface MinutePurchaseModalProps {
  open: boolean
  onClose: () => void
  onSuccess: () => void
}
```

**Implementation**:
```typescript
export function MinutePurchaseModal({ open, onClose, onSuccess }: MinutePurchaseModalProps) {
  const [minutes, setMinutes] = useState(10)
  const [isProcessing, setIsProcessing] = useState(false)
  const pricePerMinute = 0.50
  const totalPrice = minutes * pricePerMinute

  const handlePurchase = async () => {
    setIsProcessing(true)
    try {
      await api.billing.purchaseMinutes({
        minutes,
        payment_method_id: 'default' // Use user's default payment method
      })
      onSuccess()
      onClose()
    } catch (error) {
      console.error('Purchase failed:', error)
    } finally {
      setIsProcessing(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Buy More Minutes</DialogTitle>
          <DialogDescription>
            Purchase additional minutes for $0.50 per minute
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          <div>
            <Label>Number of Minutes</Label>
            <Input
              type="number"
              min={10}
              step={10}
              value={minutes}
              onChange={(e) => setMinutes(parseInt(e.target.value))}
            />
            <p className="text-xs text-muted-foreground mt-1">
              Minimum purchase: 10 minutes
            </p>
          </div>

          <div className="p-4 bg-muted rounded-lg">
            <div className="flex justify-between text-sm mb-2">
              <span>{minutes} minutes × $0.50</span>
              <span>${totalPrice.toFixed(2)}</span>
            </div>
            <div className="flex justify-between font-semibold">
              <span>Total</span>
              <span>${totalPrice.toFixed(2)}</span>
            </div>
          </div>

          <p className="text-xs text-muted-foreground">
            Minutes expire 12 months after purchase. You'll be charged using your default payment method.
          </p>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={isProcessing}>
            Cancel
          </Button>
          <Button onClick={handlePurchase} disabled={isProcessing}>
            {isProcessing ? 'Processing...' : `Purchase for $${totalPrice.toFixed(2)}`}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
```

---

## API Integration

### API Client (`lib/api/billing.ts`)

```typescript
import { apiClient } from './client'

export const billingApi = {
  // Plans
  getPlans: () => apiClient.get<{ plans: SubscriptionPlan[] }>('/billing/plans'),

  // Subscriptions
  getCurrentSubscription: () => apiClient.get<Subscription>('/billing/subscriptions/current'),
  createSubscription: (data: { plan_id: string; payment_method_id: string }) =>
    apiClient.post<Subscription>('/billing/subscriptions/create', data),
  cancelSubscription: (data: { reason?: string }) =>
    apiClient.post<{ access_until: string }>('/billing/subscriptions/cancel', data),

  // Minutes
  purchaseMinutes: (data: { minutes: number; payment_method_id: string }) =>
    apiClient.post<{ usage_record_id: string }>('/billing/minutes/purchase', data),

  // Invoices
  getInvoices: (params: { limit?: number; offset?: number; status?: string }) =>
    apiClient.get<{ invoices: Invoice[]; total: number }>('/billing/invoices', { params }),
  getInvoice: (invoiceId: string) => apiClient.get<Invoice>(`/billing/invoices/${invoiceId}`),

  // Portal
  createPortalSession: (data: { return_url: string }) =>
    apiClient.post<{ url: string }>('/billing/portal-session', data)
}
```

---

## State Management

### Custom Hooks (`hooks/useBilling.ts`)

```typescript
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'

export function useSubscription() {
  return useQuery({
    queryKey: ['subscription'],
    queryFn: api.billing.getCurrentSubscription
  })
}

export function useCreateSubscription() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: api.billing.createSubscription,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['subscription'] })
    }
  })
}

export function useCancelSubscription() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: api.billing.cancelSubscription,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['subscription'] })
    }
  })
}

export function useInvoices(params: { limit?: number; offset?: number; status?: string }) {
  return useQuery({
    queryKey: ['invoices', params],
    queryFn: () => api.billing.getInvoices(params)
  })
}

export function usePurchaseMinutes() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: api.billing.purchaseMinutes,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['usage'] })
    }
  })
}
```

---

## User Flows

### Flow 1: Upgrade from Free to Pro

```
1. User visits /billing
2. Sees "Upgrade to Pro" button
3. Clicks button → Redirects to /billing/upgrade
4. Sees plan comparison (Free vs Pro)
5. Clicks "Upgrade Now" on Pro plan
6. Stripe Elements form loads
7. Enters card details (4242 4242 4242 4242)
8. Clicks "Confirm & Subscribe"
9. Frontend creates payment method via Stripe
10. Frontend calls POST /api/v1/billing/subscriptions/create
11. Backend creates Stripe subscription
12. Webhook confirms subscription active
13. Frontend shows "Success! You're now on Pro" message
14. Redirects to /billing dashboard
```

### Flow 2: Cancel Subscription (Downgrade)

```
1. User visits /billing
2. Sees "Cancel Subscription" button
3. Clicks button → Opens confirmation dialog
4. Dialog shows: "You'll retain access until Feb 15, 2025. No refund."
5. User clicks "Confirm Cancellation"
6. Frontend calls POST /api/v1/billing/subscriptions/cancel
7. Backend updates subscription.cancel_at_period_end = true
8. Frontend shows "Subscription will end on Feb 15, 2025"
9. User retains Pro access until period ends
10. On Feb 15, webhook downgrades to Free tier
```

### Flow 3: Purchase A La Carte Minutes

```
1. User visits /billing
2. Sees "Buy More Minutes" button
3. Clicks button → Opens MinutePurchaseModal
4. Selects 60 minutes ($30.00)
5. Clicks "Purchase for $30.00"
6. Frontend calls POST /api/v1/billing/minutes/purchase
7. Backend charges default payment method
8. Minutes added to account with expires_at = now() + 12 months
9. Modal closes, usage dashboard updates
10. Email receipt sent
```

---

## Forms

### Form Validation (Zod Schemas)

```typescript
import { z } from 'zod'

export const minutePurchaseSchema = z.object({
  minutes: z.number().min(10, 'Minimum purchase is 10 minutes'),
  payment_method_id: z.string().min(1, 'Payment method required')
})

export const cancelSubscriptionSchema = z.object({
  reason: z.enum(['too_expensive', 'not_using', 'missing_features', 'other']).optional()
})
```

### React Hook Form Integration

```typescript
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'

function MinutePurchaseForm() {
  const form = useForm({
    resolver: zodResolver(minutePurchaseSchema),
    defaultValues: {
      minutes: 10,
      payment_method_id: 'default'
    }
  })

  const onSubmit = async (data: z.infer<typeof minutePurchaseSchema>) => {
    await api.billing.purchaseMinutes(data)
  }

  return (
    <form onSubmit={form.handleSubmit(onSubmit)}>
      {/* Form fields */}
    </form>
  )
}
```

---

## Accessibility

### WCAG 2.1 AA Compliance

**Keyboard Navigation**:
- All interactive elements focusable with Tab
- Modal dialogs trap focus
- Escape key closes modals
- Enter key submits forms

**Screen Reader Support**:
```tsx
<Button aria-label="Download invoice as PDF">
  <FileText className="h-4 w-4" />
</Button>

<div role="alert" aria-live="polite">
  {errorMessage}
</div>
```

**Color Contrast**:
- Text: 4.5:1 minimum contrast ratio
- Large text: 3:1 minimum contrast ratio
- Use shadcn/ui default theme (WCAG AA compliant)

**Form Labels**:
```tsx
<Label htmlFor="minutes">Number of Minutes</Label>
<Input id="minutes" type="number" {...register('minutes')} />
```

---

## Testing

### E2E Tests (Playwright)

```typescript
// tests/e2e/billing/upgrade-flow.spec.ts

import { test, expect } from '@playwright/test'

test('user can upgrade from Free to Pro', async ({ page }) => {
  // 1. Login
  await page.goto('/login')
  await page.fill('[name="email"]', 'test@example.com')
  await page.fill('[name="password"]', 'password123')
  await page.click('button[type="submit"]')

  // 2. Navigate to billing
  await page.goto('/billing')
  await expect(page.locator('text=Free Tier')).toBeVisible()

  // 3. Start upgrade
  await page.click('text=Upgrade to Pro')
  await expect(page).toHaveURL('/billing/upgrade')

  // 4. Select Pro plan
  await page.click('text=Upgrade Now')

  // 5. Fill payment form (Stripe test mode)
  const stripeFrame = page.frameLocator('iframe[name^="__privateStripeFrame"]')
  await stripeFrame.locator('[placeholder="Card number"]').fill('4242424242424242')
  await stripeFrame.locator('[placeholder="MM / YY"]').fill('12/25')
  await stripeFrame.locator('[placeholder="CVC"]').fill('123')

  // 6. Submit
  await page.click('text=Confirm & Subscribe')

  // 7. Verify success
  await expect(page.locator('text=Subscription Activated')).toBeVisible({ timeout: 10000 })
  await page.click('text=Go to Dashboard')

  // 8. Verify Pro tier
  await expect(page).toHaveURL('/billing')
  await expect(page.locator('text=Pro Tier')).toBeVisible()
})
```

---

## Frontend Agent Checklist

**Tasks for Frontend Agent**:
- [ ] Create 4 pages: /billing, /billing/upgrade, /billing/invoices, /billing/usage
- [ ] Implement 10+ components (SubscriptionCard, PlanSelector, etc.)
- [ ] Integrate Stripe Elements for payment collection
- [ ] Implement TanStack Query hooks for API calls
- [ ] Create API client functions in `lib/api/billing.ts`
- [ ] Add form validation with React Hook Form + Zod
- [ ] Implement responsive design (mobile-first)
- [ ] Ensure WCAG 2.1 AA accessibility
- [ ] Write E2E tests with Playwright
- [ ] Test with Stripe test mode cards
- [ ] Add loading states for all async operations
- [ ] Add error handling and user feedback
- [ ] Implement keyboard navigation
- [ ] Test screen reader compatibility

---

**Document Version**: 1.0
**Last Updated**: 2025-11-18
**Target Agent**: Frontend Implementation Agent
**Next Document**: F047-Agent-Prompts.md (Agent prompts for all 3 agents)
