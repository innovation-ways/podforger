// Billing TypeScript Types for F047 Stripe Integration
// These types match the backend API contracts defined in DD-F047-Backend.md

export type SubscriptionTier = 'free' | 'pro';

export type SubscriptionStatus =
  | 'active'
  | 'past_due'
  | 'canceled'
  | 'incomplete'
  | 'incomplete_expired'
  | 'trialing'
  | 'unpaid';

export type InvoiceStatus = 'draft' | 'open' | 'paid' | 'void' | 'uncollectible';

export type InvoiceType = 'subscription' | 'alacarte';

// Subscription Plan (from subscription_plans table)
export interface SubscriptionPlan {
  plan_id: number;
  name: SubscriptionTier;
  display_name: string;
  monthly_minutes: number;
  price_cents: number;
  currency: string;
  stripe_price_id: string;
  is_active: boolean;
  created_at: string;
}

// User Subscription (from user_subscriptions table)
export interface Subscription {
  subscription_id: number;
  user_id: number;
  tier: SubscriptionTier;
  status: SubscriptionStatus;
  stripe_subscription_id: string | null;
  stripe_customer_id: string;
  current_period_start: string;
  current_period_end: string;
  cancel_at_period_end: boolean;
  canceled_at: string | null;
  effective_price_cents: number;
  plan: SubscriptionPlan;
}

// Invoice (from invoices table)
export interface Invoice {
  invoice_id: number;
  user_id: number;
  stripe_invoice_id: string;
  invoice_number: string;
  invoice_type: InvoiceType;
  amount_subtotal_cents: number;
  amount_tax_cents: number;
  amount_total_cents: number;
  currency: string;
  status: InvoiceStatus;
  subscription_id: number | null;
  minutes: number | null;
  description: string | null;
  pdf_url: string | null;
  hosted_invoice_url: string | null;
  due_date: string | null;
  paid_at: string | null;
  created_at: string;
}

// Payment Method
export interface PaymentMethod {
  id: string;
  type: string;
  card?: {
    brand: string;
    last4: string;
    exp_month: number;
    exp_year: number;
  };
  billing_details?: {
    email?: string;
    name?: string;
  };
}

// API Request/Response Types

export interface CreateSubscriptionRequest {
  plan_id: number;
  payment_method_id: string;
}

export interface CreateSubscriptionResponse {
  subscription: Subscription;
  client_secret?: string; // For 3D Secure
}

export interface CancelSubscriptionRequest {
  reason?: string;
}

export interface CancelSubscriptionResponse {
  message: string;
  access_until: string;
}

export interface PurchaseMinutesRequest {
  minutes: number;
  payment_method_id: string;
}

export interface PurchaseMinutesResponse {
  usage_record_id: number;
  minutes: number;
  expires_at: string;
  amount_paid_cents: number;
}

export interface GetInvoicesRequest {
  limit?: number;
  offset?: number;
  status?: InvoiceStatus;
}

export interface GetInvoicesResponse {
  invoices: Invoice[];
  total: number;
}

export interface CreatePortalSessionRequest {
  return_url: string;
}

export interface CreatePortalSessionResponse {
  url: string;
}

export interface GetPlansResponse {
  plans: SubscriptionPlan[];
}

// Usage Record (from usage_records table)
export interface UsageRecord {
  usage_id: number;
  user_id: number;
  subscription_id: number | null;
  minutes_consumed: number;
  source: 'subscription' | 'alacarte';
  episode_id: number | null;
  expires_at: string | null;
  created_at: string;
}

// Usage Summary for Dashboard
export interface UsageSummary {
  user_id: number;
  current_period_start: string;
  current_period_end: string;
  subscription_minutes_used: number;
  subscription_minutes_total: number;
  alacarte_minutes_available: number;
  total_minutes_available: number;
  alacarte_records: UsageRecord[];
}

// ===================================================================
// Minute Package Types (F084)
// ===================================================================

/**
 * Minute package for a la carte purchases
 */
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

/**
 * API response for list packages endpoint
 */
export interface MinutePackageListResponse {
  packages: MinutePackage[];
}

/**
 * Request to create package checkout session
 */
export interface PackageCheckoutRequest {
  success_url: string;
  cancel_url: string;
}

/**
 * Response from package checkout session creation
 */
export interface PackageCheckoutResponse {
  checkout_url: string;
  session_id: string;
}
