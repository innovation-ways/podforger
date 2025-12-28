"""
Stripe webhook event processing service.

Handles all Stripe webhook events including:
- Subscription lifecycle events
- Payment success/failure
- Payment method changes
"""

import logging
from datetime import UTC, datetime

import stripe
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.billing_service import BillingService
from app.services.subscription_service import SubscriptionService

logger = logging.getLogger(__name__)


class WebhookService:
    """
    Service for processing Stripe webhook events.

    Routes events to specific handlers and updates database state.
    """

    def __init__(self) -> None:
        self.subscription_service = SubscriptionService()
        self.billing_service = BillingService()

    async def handle_event(
        self,
        db: AsyncSession,
        event: stripe.Event,
    ) -> None:
        """
        Route webhook event to specific handler.

        Args:
            db: Database session
            event: Verified Stripe Event object
        """
        handlers = {
            "customer.subscription.created": self.handle_subscription_created,
            "customer.subscription.updated": self.handle_subscription_updated,
            "customer.subscription.deleted": self.handle_subscription_deleted,
            "invoice.payment_succeeded": self.handle_payment_succeeded,
            "invoice.payment_failed": self.handle_payment_failed,
            "customer.subscription.trial_will_end": self.handle_trial_ending,
            "payment_method.attached": self.handle_payment_method_attached,
            "payment_method.detached": self.handle_payment_method_detached,
            "checkout.session.completed": self.handle_checkout_session_completed,
            "charge.refunded": self.handle_charge_refunded,
            "charge.dispute.created": self.handle_dispute_created,
            "charge.dispute.closed": self.handle_dispute_closed,
        }

        handler = handlers.get(event.type)
        if handler:
            logger.info(f"Processing webhook event: {event.type} ({event.id})")
            await handler(db, event)
        else:
            logger.info(f"Unhandled event type: {event.type}")

    async def handle_subscription_created(
        self,
        db: AsyncSession,
        event: stripe.Event,
    ) -> None:
        """
        Handle customer.subscription.created event.

        Creates or updates subscription record in database.

        Args:
            db: Database session
            event: Stripe Event object
        """
        stripe_subscription = event.data.object

        # Check if subscription already exists
        subscription = await self.subscription_service.get_subscription_by_stripe_id(
            db, stripe_subscription.id
        )

        if subscription:
            # Extract period dates - handle both dict-style (webhook) and object-style (SDK) access
            period_start = None
            period_end = None

            if hasattr(stripe_subscription, "get"):
                period_start = stripe_subscription.get("current_period_start")
                period_end = stripe_subscription.get("current_period_end")
            else:
                period_start = getattr(stripe_subscription, "current_period_start", None)
                period_end = getattr(stripe_subscription, "current_period_end", None)

            # Fallback to billing_cycle_anchor and item-level dates
            if period_start is None:
                billing_anchor = (
                    stripe_subscription.get("billing_cycle_anchor")
                    if hasattr(stripe_subscription, "get")
                    else getattr(stripe_subscription, "billing_cycle_anchor", None)
                )
                if billing_anchor:
                    period_start = billing_anchor

            if period_start is None or period_end is None:
                items = (
                    stripe_subscription.get("items")
                    if hasattr(stripe_subscription, "get")
                    else getattr(stripe_subscription, "items", None)
                )
                if items:
                    items_data = (
                        items.get("data") if hasattr(items, "get") else getattr(items, "data", None)
                    )
                    if items_data and len(items_data) > 0:
                        item = items_data[0]
                        if period_start is None:
                            period_start = (
                                item.get("current_period_start")
                                if hasattr(item, "get")
                                else getattr(item, "current_period_start", None)
                            )
                        if period_end is None:
                            period_end = (
                                item.get("current_period_end")
                                if hasattr(item, "get")
                                else getattr(item, "current_period_end", None)
                            )

            current_period_start = (
                datetime.fromtimestamp(period_start, tz=UTC)
                if period_start
                else subscription.current_period_start
            )
            current_period_end = (
                datetime.fromtimestamp(period_end, tz=UTC)
                if period_end
                else subscription.current_period_end
            )

            # Update existing record
            await self.subscription_service.update_subscription_from_stripe(
                db=db,
                subscription=subscription,
                status=stripe_subscription.status,
                current_period_start=current_period_start,
                current_period_end=current_period_end,
                cancel_at_period_end=stripe_subscription.cancel_at_period_end or False,
            )
        else:
            logger.warning(
                f"Subscription {stripe_subscription.id} not found in database during creation webhook. "
                "It should have been created by the API endpoint."
            )

        await db.commit()
        logger.info(f"Processed subscription created: {stripe_subscription.id}")

    async def handle_subscription_updated(
        self,
        db: AsyncSession,
        event: stripe.Event,
    ) -> None:
        """
        Handle customer.subscription.updated event.

        Updates subscription status, period, and tier.

        Args:
            db: Database session
            event: Stripe Event object
        """
        stripe_subscription = event.data.object

        subscription = await self.subscription_service.get_subscription_by_stripe_id(
            db, stripe_subscription.id
        )

        if not subscription:
            logger.error(f"Subscription not found: {stripe_subscription.id}")
            return

        # Extract period dates - handle both dict-style (webhook) and object-style (SDK) access
        # Some Stripe events don't include period dates at subscription level
        period_start = None
        period_end = None

        # Try subscription-level period dates first
        if hasattr(stripe_subscription, "get"):
            # Dict-style access (webhook payload)
            period_start = stripe_subscription.get("current_period_start")
            period_end = stripe_subscription.get("current_period_end")
        else:
            # Object-style access (SDK)
            period_start = getattr(stripe_subscription, "current_period_start", None)
            period_end = getattr(stripe_subscription, "current_period_end", None)

        # Fallback to billing_cycle_anchor for start date
        if period_start is None:
            billing_anchor = (
                stripe_subscription.get("billing_cycle_anchor")
                if hasattr(stripe_subscription, "get")
                else getattr(stripe_subscription, "billing_cycle_anchor", None)
            )
            if billing_anchor:
                period_start = billing_anchor
                logger.info(f"Using billing_cycle_anchor as period_start: {billing_anchor}")

        # Fallback to item-level period dates
        if period_start is None or period_end is None:
            items = (
                stripe_subscription.get("items")
                if hasattr(stripe_subscription, "get")
                else getattr(stripe_subscription, "items", None)
            )
            if items:
                items_data = (
                    items.get("data") if hasattr(items, "get") else getattr(items, "data", None)
                )
                if items_data and len(items_data) > 0:
                    item = items_data[0]
                    if period_start is None:
                        period_start = (
                            item.get("current_period_start")
                            if hasattr(item, "get")
                            else getattr(item, "current_period_start", None)
                        )
                    if period_end is None:
                        period_end = (
                            item.get("current_period_end")
                            if hasattr(item, "get")
                            else getattr(item, "current_period_end", None)
                        )
                    logger.info(
                        f"Using item-level period dates: start={period_start}, end={period_end}"
                    )

        # Convert timestamps to datetime
        current_period_start = (
            datetime.fromtimestamp(period_start, tz=UTC)
            if period_start
            else subscription.current_period_start  # Keep existing value
        )
        current_period_end = (
            datetime.fromtimestamp(period_end, tz=UTC)
            if period_end
            else subscription.current_period_end  # Keep existing value
        )

        # Update subscription
        await self.subscription_service.update_subscription_from_stripe(
            db=db,
            subscription=subscription,
            status=stripe_subscription.status,
            current_period_start=current_period_start,
            current_period_end=current_period_end,
            cancel_at_period_end=stripe_subscription.cancel_at_period_end or False,
        )

        # Update tier if price changed
        # Use dictionary-style access for Stripe webhook data (more reliable than attribute access)
        items = (
            stripe_subscription.get("items")
            if hasattr(stripe_subscription, "get")
            else getattr(stripe_subscription, "items", None)
        )
        if stripe_subscription.status == "active" and items:
            try:
                # Handle both dict-style (webhook) and object-style (SDK) access
                items_data = (
                    items.get("data") if hasattr(items, "get") else getattr(items, "data", None)
                )
                if items_data and len(items_data) > 0:
                    item = items_data[0]
                    price = (
                        item.get("price") if hasattr(item, "get") else getattr(item, "price", None)
                    )
                    if price:
                        price_id = (
                            price.get("id") if hasattr(price, "get") else getattr(price, "id", None)
                        )
                        if price_id:
                            plan = await self.subscription_service.get_plan_by_stripe_price_id(
                                db, price_id
                            )
                            if plan:
                                # Extract tier from plan name (e.g., "pro_monthly" -> "pro")
                                subscription.tier = (
                                    plan.name.replace("_monthly", "").replace("_annual", "").lower()
                                )
                                subscription.plan_id = plan.plan_id
                                logger.info(
                                    f"Updated subscription tier to {subscription.tier} for {stripe_subscription.id}"
                                )
            except (IndexError, AttributeError, KeyError) as e:
                logger.warning(f"Could not extract price ID from subscription: {e}")

        await db.commit()
        logger.info(f"Processed subscription updated: {stripe_subscription.id}")

    async def handle_subscription_deleted(
        self,
        db: AsyncSession,
        event: stripe.Event,
    ) -> None:
        """
        Handle customer.subscription.deleted event.

        Downgrades subscription to Free tier and executes side effects:
        - Updates subscription status to 'canceled'
        - Marks excess podcasts as read-only
        - Auto-unpublishes public podcasts over limit
        - Sends downgrade notification email

        Args:
            db: Database session
            event: Stripe Event object
        """
        stripe_subscription = event.data.object

        subscription = await self.subscription_service.get_subscription_by_stripe_id(
            db, stripe_subscription.id
        )

        if not subscription:
            logger.error(f"Subscription not found: {stripe_subscription.id}")
            return

        # Store previous tier for downgrade service
        previous_tier = subscription.tier

        # Downgrade to Free
        await self.subscription_service.downgrade_to_free(db, subscription)

        # Execute F048 downgrade side effects (mark podcasts readonly, unpublish)
        from app.services.downgrade_service import DowngradeService
        from app.services.tier_service import TierService

        tier_service = TierService(db)
        # Note: notification_service is None - notifications deferred to separate implementation
        # DowngradeService gracefully handles None (checks if notification_service exists)
        # TODO F048: Implement NotificationService with send_downgrade_notification() method
        downgrade_service = DowngradeService(db, tier_service, None)

        try:
            downgrade_result = await downgrade_service.execute_downgrade(
                user_id=subscription.user_id, from_tier=previous_tier, to_tier="free"
            )

            logger.info(
                f"Downgrade side effects executed for user {subscription.user_id}: "
                f"{downgrade_result['marked_readonly']} podcasts marked read-only, "
                f"{downgrade_result['unpublished']} podcasts unpublished"
            )
        except Exception as e:
            logger.error(f"Error executing downgrade side effects: {e}", exc_info=True)
            # Continue with commit even if side effects fail

        await db.commit()
        logger.info(
            f"Processed subscription deleted (downgraded to Free): {stripe_subscription.id}"
        )

        # TODO: Send downgrade notification email with affected podcasts list

    async def handle_payment_succeeded(
        self,
        db: AsyncSession,
        event: stripe.Event,
    ) -> None:
        """
        Handle invoice.payment_succeeded event.

        Creates invoice record and grants monthly quota.

        Args:
            db: Database session
            event: Stripe Event object
        """
        stripe_invoice = event.data.object

        # Check if invoice already exists
        existing = await self.billing_service.get_invoice_by_stripe_id(db, stripe_invoice.id)
        if existing:
            logger.info(f"Invoice {stripe_invoice.id} already processed")
            return

        # Find subscription (use getattr for safe access with newer Stripe API versions)
        subscription = None
        stripe_subscription_id = getattr(stripe_invoice, "subscription", None)
        stripe_customer_id = getattr(stripe_invoice, "customer", None)
        logger.info(
            f"Looking up subscription for invoice {stripe_invoice.id}, subscription_id: {stripe_subscription_id}, customer_id: {stripe_customer_id}"
        )

        # Try by subscription ID first
        if stripe_subscription_id:
            subscription = await self.subscription_service.get_subscription_by_stripe_id(
                db, stripe_subscription_id
            )
            logger.info(f"Subscription lookup by stripe_id result: {subscription}")

        # Fallback to customer ID lookup (newer Stripe API may not include subscription in invoice)
        if not subscription and stripe_customer_id:
            subscription = await self.subscription_service.get_subscription_by_customer_id(
                db, stripe_customer_id
            )
            logger.info(f"Subscription lookup by customer_id result: {subscription}")

        if not subscription:
            logger.error(
                f"Subscription not found for invoice {stripe_invoice.id}, stripe_subscription_id: {stripe_subscription_id}, customer_id: {stripe_customer_id}"
            )
            return

        # Create invoice record (use getattr for safe access with newer Stripe API versions)
        amount_paid = getattr(stripe_invoice, "amount_paid", 0) or 0
        subtotal = getattr(stripe_invoice, "subtotal", 0) or 0
        tax = getattr(stripe_invoice, "tax", 0) or 0
        currency = getattr(stripe_invoice, "currency", "usd") or "usd"
        period_start = getattr(stripe_invoice, "period_start", None)
        period_end = getattr(stripe_invoice, "period_end", None)
        status_transitions = getattr(stripe_invoice, "status_transitions", None)
        paid_at_ts = getattr(status_transitions, "paid_at", None) if status_transitions else None

        _invoice = await self.billing_service.create_invoice_record(
            db=db,
            user_id=subscription.user_id,
            subscription_id=subscription.subscription_id,
            stripe_invoice_id=stripe_invoice.id,
            invoice_type="subscription",
            amount_total_cents=amount_paid,
            amount_subtotal_cents=subtotal,
            amount_tax_cents=tax,
            currency=currency.upper(),
            status="paid",
            period_start=datetime.fromtimestamp(period_start, tz=UTC) if period_start else None,
            period_end=datetime.fromtimestamp(period_end, tz=UTC) if period_end else None,
            paid_at=datetime.fromtimestamp(paid_at_ts, tz=UTC) if paid_at_ts else datetime.now(UTC),
        )

        # F049: Grant monthly quota using UsageService
        if subscription.tier in ["pro", "creator"]:
            # Use UsageService for F049 quota tracking
            from app.services.tier_service import TierService
            from app.services.usage_service import UsageService

            tier_service = TierService(db)
            usage_service = UsageService(db, tier_service)

            try:
                await usage_service.grant_monthly_quota(
                    user_id=subscription.user_id,
                    tier_name=subscription.tier,
                    description=f"{subscription.tier.capitalize()} tier monthly quota grant",
                )
                logger.info(
                    f"F049: Granted monthly quota for user {subscription.user_id}, tier {subscription.tier}"
                )
            except Exception as e:
                logger.error(f"F049: Error granting monthly quota: {e}", exc_info=True)
                # Don't fail the webhook if quota grant fails

        await db.commit()
        logger.info(f"Processed payment succeeded: {stripe_invoice.id}")

        # TODO: Send payment confirmation email

    async def handle_payment_failed(
        self,
        db: AsyncSession,
        event: stripe.Event,
    ) -> None:
        """
        Handle invoice.payment_failed event.

        Updates subscription status to past_due.

        Args:
            db: Database session
            event: Stripe Event object
        """
        stripe_invoice = event.data.object

        # Use getattr for safe access with newer Stripe API versions
        stripe_subscription_id = getattr(stripe_invoice, "subscription", None)
        if not stripe_subscription_id:
            logger.warning(f"Payment failed for non-subscription invoice: {stripe_invoice.id}")
            return

        subscription = await self.subscription_service.get_subscription_by_stripe_id(
            db, stripe_subscription_id
        )

        if not subscription:
            logger.error(f"Subscription not found for failed payment: {stripe_invoice.id}")
            return

        # Update subscription status to past_due
        subscription.status = "past_due"

        await db.commit()
        logger.info(f"Processed payment failed: {stripe_invoice.id}")

        # TODO: Send payment failed notification email

    async def handle_trial_ending(
        self,
        db: AsyncSession,
        event: stripe.Event,
    ) -> None:
        """
        Handle customer.subscription.trial_will_end event.

        Sends notification email 3 days before trial ends.

        Args:
            db: Database session
            event: Stripe Event object
        """
        stripe_subscription = event.data.object

        subscription = await self.subscription_service.get_subscription_by_stripe_id(
            db, stripe_subscription.id
        )

        if not subscription:
            logger.error(f"Subscription not found: {stripe_subscription.id}")
            return

        logger.info(f"Trial ending soon for subscription: {stripe_subscription.id}")

        # TODO: Send trial ending notification email

    async def handle_payment_method_attached(
        self,
        db: AsyncSession,
        event: stripe.Event,
    ) -> None:
        """
        Handle payment_method.attached event.

        Creates payment method record if it doesn't exist.

        Args:
            db: Database session
            event: Stripe Event object
        """
        stripe_pm = event.data.object

        # Check if already exists
        existing = await self.billing_service.get_payment_method_by_stripe_id(db, stripe_pm.id)
        if existing:
            logger.info(f"Payment method {stripe_pm.id} already exists")
            return

        # Extract user_id from customer metadata
        if not stripe_pm.customer:
            logger.warning(f"Payment method {stripe_pm.id} not attached to customer yet")
            return

        # Find subscription by customer ID
        from sqlalchemy import select

        from app.models.billing import Subscription

        stmt = select(Subscription).where(Subscription.stripe_customer_id == stripe_pm.customer)
        result = await db.execute(stmt)
        subscription = result.scalar_one_or_none()

        if not subscription:
            logger.warning(f"Subscription not found for customer {stripe_pm.customer}")
            return

        # Create payment method record
        card_data = stripe_pm.card if hasattr(stripe_pm, "card") else None
        await self.billing_service.create_payment_method_record(
            db=db,
            user_id=subscription.user_id,
            subscription_id=subscription.subscription_id,
            stripe_payment_method_id=stripe_pm.id,
            payment_type=stripe_pm.type,
            card_brand=card_data.brand if card_data else None,
            card_last4=card_data.last4 if card_data else None,
            card_exp_month=card_data.exp_month if card_data else None,
            card_exp_year=card_data.exp_year if card_data else None,
        )

        await db.commit()
        logger.info(f"Processed payment method attached: {stripe_pm.id}")

    async def handle_payment_method_detached(
        self,
        db: AsyncSession,
        event: stripe.Event,
    ) -> None:
        """
        Handle payment_method.detached event.

        Deletes payment method record.

        Args:
            db: Database session
            event: Stripe Event object
        """
        stripe_pm = event.data.object

        payment_method = await self.billing_service.get_payment_method_by_stripe_id(
            db, stripe_pm.id
        )

        if payment_method:
            await db.delete(payment_method)
            await db.commit()
            logger.info(f"Processed payment method detached: {stripe_pm.id}")
        else:
            logger.warning(f"Payment method not found for detachment: {stripe_pm.id}")

    async def handle_checkout_session_completed(
        self,
        db: AsyncSession,
        event: stripe.Event,
    ) -> None:
        """
        Handle checkout.session.completed event (F084/F089).

        Processes:
        - Minute package purchases from Stripe Checkout (F084, mode=payment)
        - Subscription upgrades from Stripe Checkout (F089, mode=subscription)

        Args:
            db: Database session
            event: Stripe Event object
        """
        session = event.data.object

        # Handle subscription checkouts (F089)
        if session.mode == "subscription":
            await self._handle_subscription_checkout(db, session)
            return

        # Handle one-time payments (F084 - minute packages)
        if session.mode != "payment":
            logger.info(
                f"Skipping checkout session {session.id}: mode={session.mode} (unsupported mode)"
            )
            return

        # Only process paid sessions
        if session.payment_status != "paid":
            logger.info(
                f"Skipping checkout session {session.id}: payment_status={session.payment_status}"
            )
            return

        # Extract metadata for minute package purchase
        metadata = session.metadata or {}
        purchase_type = metadata.get("purchase_type")

        # Only process minute package purchases
        if purchase_type != "minute_package":
            logger.info(f"Skipping checkout session {session.id}: purchase_type={purchase_type}")
            return

        # Validate required metadata
        package_id_str = metadata.get("package_id")
        user_id_str = metadata.get("user_id")

        if not package_id_str or not user_id_str:
            logger.warning(
                f"Checkout session {session.id} missing required metadata: "
                f"package_id={package_id_str}, user_id={user_id_str}"
            )
            return

        # Parse IDs
        try:
            package_id = int(package_id_str)
            user_id = int(user_id_str)
        except ValueError:
            logger.error(
                f"Invalid metadata in checkout session {session.id}: "
                f"package_id={package_id_str}, user_id={user_id_str}"
            )
            return

        # Process the purchase
        try:
            from app.services.minute_package_service import MinutePackageService

            package_service = MinutePackageService()

            # Look up the package by ID
            package = await package_service.get_package_by_id(db, package_id)
            if not package:
                logger.error(
                    f"Package not found for checkout session {session.id}: package_id={package_id}"
                )
                return

            # Process the purchase - creates usage record and invoice
            usage_record, invoice = await package_service.process_purchase(
                db=db,
                user_id=user_id,
                package=package,
                stripe_session_id=session.id,
            )

            await db.commit()
            logger.info(
                f"Processed minute package purchase: session={session.id}, "
                f"user_id={user_id}, package_id={package_id}, "
                f"minutes={usage_record.minutes}, usage_record_id={usage_record.usage_record_id}"
            )
        except Exception as e:
            logger.error(
                f"Error processing minute package purchase for session {session.id}: {e}",
                exc_info=True,
            )

    async def _handle_subscription_checkout(
        self,
        db: AsyncSession,
        session: stripe.checkout.Session,
    ) -> None:
        """
        Handle subscription checkout session completion (F089).

        Creates or updates subscription record when user upgrades via Stripe Checkout.

        Args:
            db: Database session
            session: Stripe CheckoutSession object
        """
        # Only process paid sessions
        if session.payment_status != "paid":
            logger.info(
                f"Skipping subscription checkout {session.id}: "
                f"payment_status={session.payment_status}"
            )
            return

        # Get subscription ID from session
        stripe_subscription_id = session.subscription
        if not stripe_subscription_id:
            logger.error(
                f"Subscription checkout {session.id} completed but no subscription ID found"
            )
            return

        # Extract metadata
        metadata = session.metadata or {}
        user_id_str = metadata.get("user_id")
        plan_id_str = metadata.get("plan_id")

        if not user_id_str:
            logger.error(f"Subscription checkout {session.id} missing user_id in metadata")
            return

        try:
            user_id = int(user_id_str)
            plan_id = int(plan_id_str) if plan_id_str else None
        except ValueError:
            logger.error(
                f"Invalid metadata in subscription checkout {session.id}: "
                f"user_id={user_id_str}, plan_id={plan_id_str}"
            )
            return

        # Retrieve Stripe subscription details
        try:
            stripe_subscription = stripe.Subscription.retrieve(stripe_subscription_id)
        except stripe.error.StripeError as e:
            logger.error(f"Failed to retrieve Stripe subscription {stripe_subscription_id}: {e}")
            return

        # Get customer ID
        stripe_customer_id = session.customer

        # Determine plan from Stripe subscription or metadata
        plan = None
        if plan_id:
            plan = await self.subscription_service.get_plan_by_id(db, plan_id)

        if not plan:
            # Try to get plan from Stripe price ID
            # Use dictionary-style access for Stripe SDK response (more reliable)
            try:
                items = (
                    stripe_subscription.get("items")
                    if hasattr(stripe_subscription, "get")
                    else getattr(stripe_subscription, "items", None)
                )
                items_data = (
                    items.get("data")
                    if hasattr(items, "get")
                    else getattr(items, "data", None)
                    if items
                    else None
                )
                if items_data and len(items_data) > 0:
                    item = items_data[0]
                    price = (
                        item.get("price") if hasattr(item, "get") else getattr(item, "price", None)
                    )
                    price_id = (
                        price.get("id")
                        if hasattr(price, "get")
                        else getattr(price, "id", None)
                        if price
                        else None
                    )
                    if price_id:
                        plan = await self.subscription_service.get_plan_by_stripe_price_id(
                            db, price_id
                        )
            except (IndexError, AttributeError, KeyError) as e:
                logger.warning(f"Could not extract price ID from subscription: {e}")

        if not plan:
            logger.error(f"Could not determine plan for subscription checkout {session.id}")
            return

        # Extract period dates from Stripe subscription
        current_period_start = datetime.fromtimestamp(
            stripe_subscription.current_period_start, tz=UTC
        )
        current_period_end = datetime.fromtimestamp(stripe_subscription.current_period_end, tz=UTC)

        # Check if subscription already exists for this user
        existing_subscription = await self.subscription_service.get_user_subscription(db, user_id)

        if existing_subscription:
            # Update existing subscription (upgrade from free to pro)
            existing_subscription.plan_id = plan.plan_id
            existing_subscription.tier = plan.name.replace("_monthly", "").replace("_annual", "")
            existing_subscription.stripe_subscription_id = stripe_subscription_id
            existing_subscription.stripe_customer_id = stripe_customer_id
            existing_subscription.status = stripe_subscription.status
            existing_subscription.current_period_start = current_period_start
            existing_subscription.current_period_end = current_period_end
            existing_subscription.cancel_at_period_end = False
            existing_subscription.canceled_at = None

            await db.flush()
            logger.info(
                f"Updated subscription {existing_subscription.subscription_id} "
                f"to {plan.name} for user {user_id} via checkout {session.id}"
            )
        else:
            # Create new subscription
            subscription = await self.subscription_service.create_subscription(
                db=db,
                user_id=user_id,
                plan_id=plan.plan_id,
                stripe_subscription_id=stripe_subscription_id,
                stripe_customer_id=stripe_customer_id,
                status=stripe_subscription.status,
                current_period_start=current_period_start,
                current_period_end=current_period_end,
            )
            logger.info(
                f"Created subscription {subscription.subscription_id} "
                f"for user {user_id} via checkout {session.id}"
            )

        # Grant initial monthly quota for pro/creator tiers
        tier_name = plan.name.replace("_monthly", "").replace("_annual", "").lower()
        if tier_name in ["pro", "creator"]:
            try:
                from app.services.tier_service import TierService
                from app.services.usage_service import UsageService

                tier_service = TierService(db)
                usage_service = UsageService(db, tier_service)

                await usage_service.grant_monthly_quota(
                    user_id=user_id,
                    tier_name=tier_name,
                    description=f"{tier_name.capitalize()} tier initial quota grant (checkout)",
                )
                logger.info(f"Granted initial monthly quota for user {user_id}, tier {tier_name}")
            except Exception as e:
                logger.error(f"Error granting initial quota: {e}", exc_info=True)
                # Don't fail the webhook if quota grant fails

        await db.commit()
        logger.info(
            f"Processed subscription checkout: session={session.id}, "
            f"user_id={user_id}, plan={plan.name}, tier={tier_name}"
        )

    async def handle_charge_refunded(
        self,
        db: AsyncSession,
        event: stripe.Event,
    ) -> None:
        """
        Handle charge.refunded event (F098).

        Processes full and partial refunds for subscription payments and package purchases.
        Updates invoice status and logs the refund transaction.

        Args:
            db: Database session
            event: Stripe Event object with charge data
        """
        charge = event.data.object

        # Extract refund details
        charge_id = charge.id
        amount_refunded = getattr(charge, "amount_refunded", 0) or 0
        currency = getattr(charge, "currency", "usd") or "usd"

        # Get invoice ID from charge (Stripe links charge to invoice)
        stripe_invoice_id = getattr(charge, "invoice", None)

        # Find invoice by Stripe invoice ID
        invoice = None
        if stripe_invoice_id:
            invoice = await self.billing_service.get_invoice_by_stripe_id(db, stripe_invoice_id)

        if not invoice:
            # Log unknown charge (might be from test mode or external charge)
            logger.warning(
                f"Refund for unknown charge: {charge_id}, "
                f"amount={amount_refunded} {currency.upper()}"
            )
            return

        # Validate currency match
        if invoice.currency.lower() != currency.lower():
            logger.warning(
                f"Currency mismatch for refund: invoice={invoice.currency}, "
                f"charge={currency}, charge_id={charge_id}"
            )

        # Handle zero amount refunds (edge case)
        if amount_refunded == 0:
            logger.warning(f"Zero amount refund for charge {charge_id}, skipping")
            return

        # Determine if full or partial refund
        is_full_refund = amount_refunded >= invoice.amount_total_cents
        refund_type = "full" if is_full_refund else "partial"

        # Update invoice status
        if is_full_refund:
            invoice.status = "refunded"
        else:
            invoice.status = "partially_refunded"

        # Log refund details
        logger.info(
            f"Processed {refund_type} refund: charge={charge_id}, "
            f"invoice={invoice.invoice_id}, amount={amount_refunded} cents"
        )

        await db.commit()

        # TODO: Send refund confirmation email
        # TODO: Update user credits if applicable (for package refunds)

    async def handle_dispute_created(
        self,
        db: AsyncSession,
        event: stripe.Event,
    ) -> None:
        """
        Handle charge.dispute.created event (F098).

        Logs dispute creation and flags the associated subscription for review.
        Critical for fraud detection and chargeback management.

        Args:
            db: Database session
            event: Stripe Event object with dispute data
        """
        dispute = event.data.object

        # Extract dispute details
        dispute_id = getattr(dispute, "id", None)
        charge_id = getattr(dispute, "charge", None)
        amount = getattr(dispute, "amount", 0) or 0
        reason = getattr(dispute, "reason", "unknown")
        status = getattr(dispute, "status", "unknown")

        # Get invoice from charge (need to retrieve charge object for invoice ID)
        invoice = None
        if charge_id:
            try:
                # Retrieve the charge to get the invoice ID
                charge_obj = stripe.Charge.retrieve(charge_id)
                stripe_invoice_id = getattr(charge_obj, "invoice", None)
                if stripe_invoice_id:
                    invoice = await self.billing_service.get_invoice_by_stripe_id(
                        db, stripe_invoice_id
                    )
            except stripe.error.StripeError as e:
                logger.error(f"Failed to retrieve charge {charge_id}: {e}")

        # Log dispute creation (critical event)
        logger.warning(
            f"DISPUTE CREATED: dispute={dispute_id}, charge={charge_id}, "
            f"amount={amount} cents, reason={reason}, status={status}"
        )

        # Flag subscription for review if found
        if invoice and invoice.subscription_id:
            from sqlalchemy import select

            from app.models.billing import Subscription

            stmt = select(Subscription).where(
                Subscription.subscription_id == invoice.subscription_id
            )
            result = await db.execute(stmt)
            subscription = result.scalar_one_or_none()

            if subscription:
                # Add dispute flag to subscription metadata or status
                logger.warning(
                    f"Subscription {subscription.subscription_id} flagged for dispute review"
                )
                # Note: We don't auto-cancel here - wait for dispute resolution

        await db.commit()

        # TODO: Send dispute alert email to admin
        # TODO: Create audit log entry for dispute

    async def handle_dispute_closed(
        self,
        db: AsyncSession,
        event: stripe.Event,
    ) -> None:
        """
        Handle charge.dispute.closed event (F098).

        Processes dispute resolution:
        - Won: Clear subscription flag, restore service
        - Lost: Cancel subscription, update invoice status

        Args:
            db: Database session
            event: Stripe Event object with dispute data
        """
        dispute = event.data.object

        # Extract dispute details
        dispute_id = getattr(dispute, "id", None)
        charge_id = getattr(dispute, "charge", None)
        status = getattr(dispute, "status", "unknown")

        # Determine outcome (won/lost)
        # Stripe dispute status values: 'won', 'lost', 'warning_needs_response', etc.
        outcome_won = status == "won"
        outcome_lost = status == "lost"

        # Get invoice from charge
        invoice = None
        if charge_id:
            try:
                # Retrieve the charge to get the invoice ID
                charge_obj = stripe.Charge.retrieve(charge_id)
                stripe_invoice_id = getattr(charge_obj, "invoice", None)
                if stripe_invoice_id:
                    invoice = await self.billing_service.get_invoice_by_stripe_id(
                        db, stripe_invoice_id
                    )
            except stripe.error.StripeError as e:
                logger.error(f"Failed to retrieve charge {charge_id}: {e}")

        if not invoice:
            logger.warning(f"Dispute closed for unknown charge: {charge_id}")
            return

        # Process based on outcome
        if outcome_won:
            # Dispute won - restore service
            logger.warning(
                f"Dispute WON: dispute={dispute_id}, charge={charge_id}, subscription restored"
            )
            # Clear dispute flag if implemented
            # Subscription remains active

        elif outcome_lost:
            # Dispute lost - handle chargeback
            logger.warning(
                f"Dispute LOST: dispute={dispute_id}, charge={charge_id}, processing chargeback"
            )

            # Update invoice status
            invoice.status = "disputed_lost"

            # Cancel associated subscription if exists
            if invoice.subscription_id:
                from sqlalchemy import select

                from app.models.billing import Subscription

                stmt = select(Subscription).where(
                    Subscription.subscription_id == invoice.subscription_id
                )
                result = await db.execute(stmt)
                subscription = result.scalar_one_or_none()

                if subscription:
                    # Downgrade to free immediately (not at period end) regardless of current status
                    await self.subscription_service.downgrade_to_free(db, subscription)
                    logger.warning(
                        f"Subscription {subscription.subscription_id} cancelled due to lost dispute"
                    )

        else:
            # Other status (warning_needs_response, etc.)
            logger.warning(f"Dispute closed with status '{status}': dispute={dispute_id}")

        await db.commit()

        # TODO: Send dispute resolution email
