from .cart import Cart
from .models import Category


def cart(request):
    """Adds `cart_count` (navbar badge) and `categories` (navbar menu) to every template."""
    return {"cart_count": len(Cart(request)), "categories": Category.objects.all()}
