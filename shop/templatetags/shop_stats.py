from django import template
from django.db.models import Sum

from shop.models import Order, Product, Ticket

register = template.Library()


@register.simple_tag
def dashboard_stats():
    """Numbers shown on the admin home page."""
    return {
        "products": Product.objects.filter(is_active=True).count(),
        "pending_orders": Order.objects.filter(status=Order.STATUS_PENDING).count(),
        "revenue": Order.objects.filter(status=Order.STATUS_PAID).aggregate(t=Sum("total"))["t"] or 0,
        "open_tickets": Ticket.objects.filter(is_resolved=False).count(),
    }
