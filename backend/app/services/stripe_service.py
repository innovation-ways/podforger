"""
Stripe API service wrapper.

Handles all direct interactions with the Stripe API including:
- Customer management
- Subscription creation/cancellation
- Payment method attachment
- Invoice creation and payment
- Webhook signature verification
- Customer Portal session creation
"""

import logging

import stripe
from stripe import Customer, Event, Invoice, PaymentMethod, Subscription
from stripe.billing_portal import Session as PortalSession
from stripe.checkout import Session as CheckoutSession

from app.core.config import settings

logger = logging.getLogger(__name__)


class StripeService:
    """
    Service for Stripe API operations.

    Wrapper around stripe-python SDK with error handling and logging.
    Initializes Stripe API key on instantiation.
    """

    def __init__(self, api_key: str | None = None):
        """
        Initialize Stripe service with API key.

        Args:
            api_key: Stripe secret key (defaults to settings.STRIPE_SECRET_KEY)
        """
        self.api_key = api_key or settings.STRIPE_SECRET_KEY
        if self.api_key:
            stripe.api_key = self.api_key
        else:
            logger.warning("Stripe API key not configured")

    async def get_or_create_customer(
        self,
        email: str,
        name: str,
        user_id: int,
        stripe_customer_id: str | None = None,
    ) -> Customer:
        """
        Get existing Stripe customer or create new one.

        Args:
            email: User email address
            name: User full name
            user_id: Internal user ID (stored in metadata)
            stripe_customer_id: Existing Stripe customer ID (if known)

        Returns:
            Stripe Customer object

        Raises:
            stripe.error.StripeError: On Stripe API errors
        """
        try:
            if stripe_customer_id:
                # Retrieve existing customer
                logger.info(f"Retrieving Stripe customer: {stripe_customer_id}")
                return Customer.retrieve(stripe_customer_id)

            # Create new customer
            logger.info(f"Creating Stripe customer for user {user_id}")
            customer = Customer.create(
                email=email,
                name=name,
                metadata={"user_id": str(user_id)},
            )
            logger.info(f"Created Stripe customer: {customer.id}")
            return customer

        except stripe.error.StripeError as e:
            logger.error(f"Stripe customer error: {e}")
            raise

    async def create_subscription(
        self,
        customer_id: str,
        price_id: str,
        payment_method_id: str,
    ) -> Subscription:
        """
        Create Stripe subscription with immediate payment.

        Args:
            customer_id: Stripe customer ID
            price_id: Stripe price ID for subscription
            payment_method_id: Stripe payment method ID

        Returns:
            Stripe Subscription object

        Raises:
            stripe.error.CardError: On payment failures
            stripe.error.StripeError: On other Stripe errors
        """
        try:
            logger.info(f"Creating subscription for customer {customer_id}")

            # Attach payment method to customer
            PaymentMethod.attach(
                payment_method_id,
                customer=customer_id,
            )

            # Set as default payment method
            Customer.modify(
                customer_id,
                invoice_settings={"default_payment_method": payment_method_id},
            )

            # Create subscription
            subscription = Subscription.create(
                customer=customer_id,
                items=[{"price": price_id}],
                default_payment_method=payment_method_id,
                expand=["latest_invoice.payment_intent"],
            )

            logger.info(f"Created subscription: {subscription.id}")
            return subscription

        except stripe.error.CardError as e:
            logger.error(f"Card payment error: {e.user_message}")
            raise
        except stripe.error.StripeError as e:
            logger.error(f"Stripe subscription error: {e}")
            raise

    async def cancel_subscription(
        self,
        subscription_id: str,
        at_period_end: bool = True,
    ) -> Subscription:
        """
        Cancel Stripe subscription.

        Args:
            subscription_id: Stripe subscription ID
            at_period_end: If True, cancel at period end; if False, cancel immediately

        Returns:
            Updated Stripe Subscription object

        Raises:
            stripe.error.StripeError: On Stripe API errors
        """
        try:
            logger.info(f"Canceling subscription {subscription_id} (at_period_end={at_period_end})")

            if at_period_end:
                subscription = Subscription.modify(
                    subscription_id,
                    cancel_at_period_end=True,
                )
            else:
                subscription = Subscription.delete(subscription_id)

            logger.info(f"Canceled subscription: {subscription_id}")
            return subscription

        except stripe.error.StripeError as e:
            logger.error(f"Stripe cancel subscription error: {e}")
            raise

    async def reactivate_subscription(
        self,
        subscription_id: str,
    ) -> Subscription:
        """
        Reactivate canceled subscription (undo cancel_at_period_end).

        Args:
            subscription_id: Stripe subscription ID

        Returns:
            Updated Stripe Subscription object

        Raises:
            stripe.error.StripeError: On Stripe API errors
        """
        try:
            logger.info(f"Reactivating subscription {subscription_id}")

            subscription = Subscription.modify(
                subscription_id,
                cancel_at_period_end=False,
            )

            logger.info(f"Reactivated subscription: {subscription_id}")
            return subscription

        except stripe.error.StripeError as e:
            logger.error(f"Stripe reactivate subscription error: {e}")
            raise

    async def attach_payment_method(
        self,
        payment_method_id: str,
        customer_id: str,
    ) -> PaymentMethod:
        """
        Attach payment method to customer.

        Args:
            payment_method_id: Stripe payment method ID
            customer_id: Stripe customer ID

        Returns:
            Stripe PaymentMethod object

        Raises:
            stripe.error.StripeError: On Stripe API errors
        """
        try:
            logger.info(f"Attaching payment method {payment_method_id} to customer {customer_id}")

            payment_method = PaymentMethod.attach(
                payment_method_id,
                customer=customer_id,
            )

            logger.info(f"Attached payment method: {payment_method_id}")
            return payment_method

        except stripe.error.StripeError as e:
            logger.error(f"Stripe attach payment method error: {e}")
            raise

    async def detach_payment_method(
        self,
        payment_method_id: str,
    ) -> PaymentMethod:
        """
        Detach payment method from customer.

        Args:
            payment_method_id: Stripe payment method ID

        Returns:
            Stripe PaymentMethod object

        Raises:
            stripe.error.StripeError: On Stripe API errors
        """
        try:
            logger.info(f"Detaching payment method {payment_method_id}")

            payment_method = PaymentMethod.detach(payment_method_id)

            logger.info(f"Detached payment method: {payment_method_id}")
            return payment_method

        except stripe.error.StripeError as e:
            logger.error(f"Stripe detach payment method error: {e}")
            raise

    async def set_default_payment_method(
        self,
        customer_id: str,
        payment_method_id: str,
    ) -> Customer:
        """
        Set default payment method for customer.

        Args:
            customer_id: Stripe customer ID
            payment_method_id: Stripe payment method ID

        Returns:
            Updated Stripe Customer object

        Raises:
            stripe.error.StripeError: On Stripe API errors
        """
        try:
            logger.info(
                f"Setting default payment method {payment_method_id} for customer {customer_id}"
            )

            customer = Customer.modify(
                customer_id,
                invoice_settings={"default_payment_method": payment_method_id},
            )

            logger.info(f"Set default payment method: {payment_method_id}")
            return customer

        except stripe.error.StripeError as e:
            logger.error(f"Stripe set default payment method error: {e}")
            raise

    async def create_invoice_item_and_pay(
        self,
        customer_id: str,
        description: str,
        amount_cents: int,
        payment_method_id: str,
    ) -> Invoice:
        """
        Create invoice item, finalize invoice, and charge payment method.

        Used for a la carte minute purchases.

        Args:
            customer_id: Stripe customer ID
            description: Item description
            amount_cents: Amount in cents
            payment_method_id: Stripe payment method ID

        Returns:
            Paid Stripe Invoice object

        Raises:
            stripe.error.CardError: On payment failures
            stripe.error.StripeError: On other Stripe errors
        """
        try:
            logger.info(
                f"Creating invoice for customer {customer_id}: {description} (${amount_cents / 100:.2f})"
            )

            # Create invoice item
            stripe.InvoiceItem.create(
                customer=customer_id,
                amount=amount_cents,
                currency="usd",
                description=description,
            )

            # Create and finalize invoice
            invoice = Invoice.create(
                customer=customer_id,
                auto_advance=True,  # Automatically finalize
            )

            # Pay invoice immediately
            invoice = Invoice.pay(
                invoice.id,
                payment_method=payment_method_id,
            )

            logger.info(f"Paid invoice: {invoice.id}")
            return invoice

        except stripe.error.CardError as e:
            logger.error(f"Card payment error: {e.user_message}")
            raise
        except stripe.error.StripeError as e:
            logger.error(f"Stripe invoice error: {e}")
            raise

    async def create_checkout_session(
        self,
        customer_id: str,
        line_items: list[dict],
        mode: str,
        success_url: str,
        cancel_url: str,
        metadata: dict | None = None,
    ) -> CheckoutSession:
        """
        Create Stripe Checkout session for one-time payments.

        Used for minute package purchases (F084).

        Args:
            customer_id: Stripe customer ID
            line_items: List of line items with price_data
            mode: Checkout mode ('payment' for one-time, 'subscription' for recurring)
            success_url: URL to redirect after successful payment
            cancel_url: URL to redirect after cancelled checkout
            metadata: Additional metadata to attach to session

        Returns:
            Stripe CheckoutSession object with URL for redirect

        Raises:
            stripe.error.StripeError: On Stripe API errors
        """
        try:
            logger.info(f"Creating checkout session for customer {customer_id}")

            session = CheckoutSession.create(
                customer=customer_id,
                line_items=line_items,
                mode=mode,
                success_url=success_url,
                cancel_url=cancel_url,
                metadata=metadata or {},
            )

            logger.info(f"Created checkout session: {session.id}")
            return session

        except stripe.error.StripeError as e:
            logger.error(f"Stripe checkout session error: {e}")
            raise

    async def create_portal_session(
        self,
        customer_id: str,
        return_url: str,
    ) -> PortalSession:
        """
        Create Stripe Customer Portal session.

        Allows customer to manage billing, payment methods, and subscriptions.

        Args:
            customer_id: Stripe customer ID
            return_url: URL to redirect after portal session

        Returns:
            Stripe PortalSession object

        Raises:
            stripe.error.StripeError: On Stripe API errors
        """
        try:
            logger.info(f"Creating portal session for customer {customer_id}")

            session = PortalSession.create(
                customer=customer_id,
                return_url=return_url,
            )

            logger.info(f"Created portal session: {session.id}")
            return session

        except stripe.error.StripeError as e:
            logger.error(f"Stripe portal session error: {e}")
            raise

    def verify_webhook_signature(
        self,
        payload: bytes,
        signature: str,
        secret: str,
    ) -> Event:
        """
        Verify Stripe webhook signature and construct event.

        CRITICAL: Always verify signatures to prevent spoofed webhooks.

        Args:
            payload: Raw request body
            signature: Stripe-Signature header value
            secret: Webhook signing secret

        Returns:
            Verified Stripe Event object

        Raises:
            ValueError: On invalid payload
            stripe.error.SignatureVerificationError: On signature verification failure
        """
        try:
            event = stripe.Webhook.construct_event(payload, signature, secret)
            logger.info(f"Verified webhook event: {event.type} ({event.id})")
            return event

        except ValueError as e:
            logger.error(f"Invalid webhook payload: {e}")
            raise
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Invalid webhook signature: {e}")
            raise

    async def modify_subscription_price(
        self,
        subscription_id: str,
        new_price_id: str,
        proration_behavior: str = "create_prorations",
    ) -> Subscription:
        """
        Modify subscription to use a different price (billing interval switch).

        CRITICAL: This creates an invoice with proration. The customer is charged
        automatically if they have a payment method on file. Database updates
        should ONLY happen via webhook after payment confirmation.

        Args:
            subscription_id: Stripe subscription ID
            new_price_id: New Stripe price ID to switch to
            proration_behavior: How to handle proration:
                - "create_prorations": Create prorated invoice items (default)
                - "none": No proration
                - "always_invoice": Always create invoice immediately

        Returns:
            Updated Stripe Subscription object

        Raises:
            stripe.error.CardError: On payment failures
            stripe.error.StripeError: On other Stripe errors
        """
        try:
            logger.info(
                f"Modifying subscription {subscription_id} to price {new_price_id} "
                f"(proration: {proration_behavior})"
            )

            # Get current subscription with items expanded
            current_sub = Subscription.retrieve(
                subscription_id,
                expand=["items"],
            )

            # Access items from the expanded list
            if not current_sub.get("items") or not current_sub["items"].get("data"):
                raise stripe.error.InvalidRequestError(
                    message="Subscription has no items",
                    param="subscription_id",
                )

            item_id = current_sub["items"]["data"][0]["id"]

            # Modify subscription with new price
            subscription = Subscription.modify(
                subscription_id,
                items=[
                    {
                        "id": item_id,
                        "price": new_price_id,
                    }
                ],
                proration_behavior=proration_behavior,
                expand=["latest_invoice.payment_intent"],
            )

            logger.info(
                f"Modified subscription {subscription_id}: "
                f"status={subscription.status}, "
                f"latest_invoice={getattr(subscription.latest_invoice, 'id', None)}"
            )
            return subscription

        except stripe.error.CardError as e:
            logger.error(f"Card payment error during subscription modification: {e.user_message}")
            raise
        except stripe.error.StripeError as e:
            logger.error(f"Stripe subscription modification error: {e}")
            raise

    async def create_subscription_schedule(
        self,
        subscription_id: str,
        new_price_id: str,
    ) -> stripe.SubscriptionSchedule:
        """
        Schedule subscription to change price at end of current period.

        Used for annual → monthly switches where change applies at renewal.

        Args:
            subscription_id: Stripe subscription ID
            new_price_id: New Stripe price ID to switch to at period end

        Returns:
            Stripe SubscriptionSchedule object

        Raises:
            stripe.error.StripeError: On Stripe API errors
        """
        try:
            logger.info(
                f"Creating subscription schedule for {subscription_id} "
                f"to switch to {new_price_id} at period end"
            )

            # Get current subscription details with items expanded
            current_sub = Subscription.retrieve(subscription_id, expand=["items"])

            # Extract current price ID using dictionary-style access
            if not current_sub.get("items") or not current_sub["items"].get("data"):
                raise stripe.error.InvalidRequestError(
                    message="Subscription has no items",
                    param="subscription_id",
                )
            current_price_id = current_sub["items"]["data"][0]["price"]["id"]

            # Create schedule from existing subscription
            schedule = stripe.SubscriptionSchedule.create(
                from_subscription=subscription_id,
            )

            # Release the schedule and update subscription to switch at period end
            # This schedules the price change for the next billing cycle
            schedule = stripe.SubscriptionSchedule.modify(
                schedule.id,
                phases=[
                    {
                        # Current phase - keep until end of current period
                        "items": [{"price": current_price_id}],
                        "start_date": current_sub["current_period_start"],
                        "end_date": current_sub["current_period_end"],
                    },
                    {
                        # Next phase - switch to new price
                        "items": [{"price": new_price_id}],
                        "start_date": current_sub["current_period_end"],
                    },
                ],
            )

            logger.info(f"Created subscription schedule: {schedule.id}")
            return schedule

        except stripe.error.StripeError as e:
            logger.error(f"Stripe subscription schedule error: {e}")
            raise

    async def create_refund(
        self,
        charge_id: str,
        amount_cents: int,
        reason: str = "requested_by_customer",
    ) -> stripe.Refund:
        """
        Create refund for charge.

        Args:
            charge_id: Stripe charge ID
            amount_cents: Refund amount in cents
            reason: Refund reason

        Returns:
            Stripe Refund object

        Raises:
            stripe.error.StripeError: On Stripe API errors
        """
        try:
            logger.info(f"Creating refund for charge {charge_id}: ${amount_cents / 100:.2f}")

            refund = stripe.Refund.create(
                charge=charge_id,
                amount=amount_cents,
                reason=reason,
            )

            logger.info(f"Created refund: {refund.id}")
            return refund

        except stripe.error.StripeError as e:
            logger.error(f"Stripe refund error: {e}")
            raise
