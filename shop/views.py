from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .cart import MAX_QUANTITY, Cart
from . import payments
from .forms import CheckoutForm, SignUpForm, TicketForm
from .models import Category, Order, OrderItem, Product


PAGE_SIZE = 12


def _catalog(request, category=None):
    """Product list with optional category filter, ?q= search and pagination."""
    products = Product.objects.filter(is_active=True).select_related("category")
    if category:
        products = products.filter(category=category)
    q = request.GET.get("q", "").strip()
    if q:
        products = products.filter(
            Q(name__icontains=q) | Q(short_description__icontains=q) | Q(description__icontains=q)
        )
    page_obj = Paginator(products, PAGE_SIZE).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return render(request, "shop/index.html", {
        "products": page_obj,
        "page_obj": page_obj,
        "category": category,
        "q": q,
        "querystring": params.urlencode(),
        "title": category.name if category else "Home",
    })


def index(request):
    return _catalog(request)


def category_products(request, slug):
    return _catalog(request, get_object_or_404(Category, slug=slug))


def view_products(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    related_products = Product.objects.filter(is_active=True).exclude(pk=product.pk)[:4]
    return render(request, "shop/product-details.html", {
        "product": product,
        "related_products": related_products,
        "max_quantity": MAX_QUANTITY,
        "title": product.name,
    })


def view_support(request):
    if request.method == "POST":
        form = TicketForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Thanks! Your ticket has been sent - we will get back to you soon.")
            return redirect("support-page")
    else:
        form = TicketForm()
    return render(request, "shop/support.html", {"form": form, "title": "Support"})


def cart_detail(request):
    lines, total = Cart(request).lines()
    return render(request, "shop/cart.html", {
        "lines": lines, "total": total, "max_quantity": MAX_QUANTITY, "title": "Cart",
    })


def _parse_quantity(raw):
    try:
        quantity = int(raw)
    except (TypeError, ValueError):
        return 1
    return max(1, min(quantity, MAX_QUANTITY))


@require_POST
def cart_add(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    Cart(request).add(product, _parse_quantity(request.POST.get("quantity")))
    messages.success(request, f"{product.name} was added to your cart.")
    next_url = request.POST.get("next", "")
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(next_url)
    return redirect("cart-page")


@require_POST
def cart_update(request, slug):
    product = get_object_or_404(Product, slug=slug)
    cart = Cart(request)
    try:
        quantity = int(request.POST.get("quantity", ""))
    except ValueError:
        messages.error(request, "Please enter a valid quantity.")
        return redirect("cart-page")
    if quantity <= 0:
        cart.remove(product)
        messages.info(request, f"{product.name} was removed from your cart.")
    else:
        cart.set_quantity(product, quantity)
    return redirect("cart-page")


@require_POST
def cart_remove(request, slug):
    product = get_object_or_404(Product, slug=slug)
    Cart(request).remove(product)
    messages.info(request, f"{product.name} was removed from your cart.")
    return redirect("cart-page")


@require_POST
def cart_clear(request):
    Cart(request).clear()
    messages.info(request, "Your cart is now empty.")
    return redirect("cart-page")


# ---------------------------------------------------------------- accounts
def signup(request):
    if request.user.is_authenticated:
        return redirect("home-page")
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # the session (and cart) is kept
            messages.success(request, f"Welcome, {user.username}! Your account was created.")
            next_url = request.POST.get("next", "")
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("home-page")
    else:
        form = SignUpForm()
    return render(request, "shop/signup.html", {
        "form": form, "next": request.GET.get("next", ""), "title": "Sign up",
    })


# ---------------------------------------------------------------- checkout / orders
@login_required
def checkout(request):
    cart = Cart(request)
    lines, total = cart.lines()
    if not lines:
        messages.info(request, "Your cart is empty.")
        return redirect("cart-page")

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                order = form.save(commit=False)
                order.user = request.user
                order.total = total
                order.save()
                OrderItem.objects.bulk_create([
                    OrderItem(
                        order=order, product=line["product"], name=line["product"].name,
                        price=line["product"].price, quantity=line["quantity"],
                    )
                    for line in lines
                ])
            cart.clear()
            if order.payment_method == Order.PAYMENT_ONLINE:
                return redirect("order-pay", pk=order.pk)
            messages.success(request, "Your order was placed. You will pay on delivery.")
            return redirect("order-detail", pk=order.pk)
    else:
        form = CheckoutForm(initial={"full_name": request.user.get_full_name()})
    return render(request, "shop/checkout.html", {
        "form": form, "lines": lines, "total": total, "title": "Checkout",
    })


@login_required
def order_list(request):
    orders = request.user.orders.all()
    return render(request, "shop/orders.html", {"orders": orders, "title": "My orders"})


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.prefetch_related("items"), pk=pk, user=request.user)
    return render(request, "shop/order-detail.html", {"order": order, "title": f"Order #{order.pk}"})


@login_required
def order_pay(request, pk):
    """Sandbox payment page - see payments.py for how to plug in a real gateway."""
    order = get_object_or_404(Order, pk=pk, user=request.user)
    if not order.is_payable:
        messages.info(request, "This order does not need an online payment.")
        return redirect("order-detail", pk=order.pk)
    if request.method == "POST":
        if request.POST.get("action") == "pay":
            payments.mark_paid(order)
            messages.success(request, f"Payment received. Thank you! (Order #{order.pk})")
        else:
            messages.warning(request, "Payment was cancelled. You can pay later from your order page.")
        return redirect("order-detail", pk=order.pk)
    return render(request, "shop/payment.html", {"order": order, "title": "Payment"})


@login_required
@require_POST
def order_cancel(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    if order.status == Order.STATUS_PENDING:
        order.status = Order.STATUS_CANCELLED
        order.save(update_fields=["status"])
        messages.info(request, f"Order #{order.pk} was cancelled.")
    return redirect("order-detail", pk=order.pk)
