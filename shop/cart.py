from decimal import Decimal

from .models import Product

CART_SESSION_KEY = "cart"
MAX_QUANTITY = 99


class Cart:
    """A small session-based shopping cart: {product pk (str): quantity}."""

    def __init__(self, request):
        self.session = request.session
        self.data = self.session.get(CART_SESSION_KEY, {})

    def add(self, product, quantity=1):
        key = str(product.pk)
        total = self.data.get(key, 0) + quantity
        self.data[key] = max(1, min(total, MAX_QUANTITY))
        self._save()

    def set_quantity(self, product, quantity):
        self.data[str(product.pk)] = max(1, min(quantity, MAX_QUANTITY))
        self._save()

    def remove(self, product):
        self.data.pop(str(product.pk), None)
        self._save()

    def clear(self):
        self.data = {}
        self._save()

    def __len__(self):
        """Total number of items (sum of quantities) - used for the navbar badge."""
        return sum(self.data.values())

    def lines(self):
        """Return (lines, total). Inactive/deleted products are skipped."""
        products = Product.objects.filter(pk__in=[int(pk) for pk in self.data], is_active=True)
        lines = []
        total = Decimal("0")
        for product in products:
            quantity = self.data[str(product.pk)]
            subtotal = product.price * quantity
            total += subtotal
            lines.append({"product": product, "quantity": quantity, "subtotal": subtotal})
        return lines, total

    def _save(self):
        self.session[CART_SESSION_KEY] = self.data
        self.session.modified = True
