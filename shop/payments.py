"""Payment helpers.

IMPORTANT: the "online" payment in this project is a *sandbox*: the payment page
only simulates a gateway (no card data is collected and no money moves).

To accept real payments, connect a provider (Stripe, Zarinpal, ...):
  1. in `order_pay` create a payment request at the provider and redirect the user to it,
  2. add a callback view that verifies the payment with the provider,
  3. call `mark_paid(order)` only after that verification succeeds.
"""
from django.utils import timezone

from .models import Order


def mark_paid(order):
    """Mark a pending order as paid. Returns False if it was not pending."""
    if order.status != Order.STATUS_PENDING:
        return False
    order.status = Order.STATUS_PAID
    order.paid_at = timezone.now()
    order.save(update_fields=["status", "paid_at"])
    return True
