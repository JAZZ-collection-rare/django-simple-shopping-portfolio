from django.contrib import admin
from django.templatetags.static import static
from django.utils import timezone
from django.utils.html import format_html

from .models import Category, Order, OrderItem, Product, Ticket

admin.site.site_header = "Productivity Shop"
admin.site.site_title = "Productivity admin"
admin.site.index_title = "Dashboard"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "product_count")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}

    @admin.display(description="Products")
    def product_count(self, obj):
        return obj.products.count()


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("thumbnail", "name", "category", "price", "old_price", "is_active")
    list_display_links = ("thumbnail", "name")
    list_editable = ("price", "old_price", "is_active")
    list_filter = ("category", "is_active")
    list_per_page = 20
    search_fields = ("name", "slug", "description")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("thumbnail",)
    actions = ["activate", "deactivate"]
    fieldsets = (
        ("Basic info", {
            "fields": ("name", "slug", "category", "is_active"),
            "description": "Inactive products are hidden from the shop but kept in the database.",
        }),
        ("Pricing", {
            "fields": ("price", "old_price"),
            "description": "Fill 'old price' only for discounted products - it is shown struck through.",
        }),
        ("Content", {
            "fields": ("short_description", "description", "image", "thumbnail"),
            "description": "Put the picture in shop/static/shop/images/ and type its file name in 'image'.",
        }),
    )

    @admin.display(description="Picture")
    def thumbnail(self, obj):
        if not obj or not obj.image:
            return "-"
        return format_html(
            '<img src="{}" alt="" style="height:48px;width:auto;border-radius:6px">',
            static(f"shop/images/{obj.image}"),
        )

    @admin.action(description="Show selected products in the shop")
    def activate(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(request, f"{count} product(s) are now visible in the shop.")

    @admin.action(description="Hide selected products from the shop")
    def deactivate(self, request, queryset):
        count = queryset.update(is_active=False)
        self.message_user(request, f"{count} product(s) are now hidden.")


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("last_name", "first_name", "email", "short_message", "is_resolved", "created_at")
    list_editable = ("is_resolved",)
    list_filter = ("is_resolved", "created_at")
    date_hierarchy = "created_at"
    search_fields = ("first_name", "last_name", "email", "content")
    readonly_fields = ("created_at",)
    actions = ["resolve"]

    @admin.display(description="Message")
    def short_message(self, obj):
        return obj.content if len(obj.content) <= 60 else obj.content[:57] + "..."

    @admin.action(description="Mark selected tickets as resolved")
    def resolve(self, request, queryset):
        count = queryset.update(is_resolved=True)
        self.message_user(request, f"{count} ticket(s) marked as resolved.")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ("product", "name", "price", "quantity")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "full_name", "total", "payment_method", "status_badge", "created_at")
    list_display_links = ("id", "user")
    list_filter = ("status", "payment_method")
    date_hierarchy = "created_at"
    list_per_page = 25
    search_fields = ("user__username", "full_name", "phone", "city")
    readonly_fields = ("user", "total", "created_at", "paid_at")
    inlines = [OrderItemInline]
    actions = ["mark_paid", "mark_cancelled"]
    fieldsets = (
        ("Order", {"fields": ("user", "status", "payment_method", "total", "created_at", "paid_at")}),
        ("Shipping", {"fields": ("full_name", "phone", "address", "city", "postal_code")}),
    )

    @admin.display(description="Status", ordering="status")
    def status_badge(self, obj):
        colors = {"paid": "#2e7d32", "pending": "#b7791f", "cancelled": "#6b7280"}
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 10px;border-radius:999px;font-size:12px">{}</span>',
            colors.get(obj.status, "#6b7280"), obj.get_status_display(),
        )

    @admin.action(description="Mark selected orders as paid")
    def mark_paid(self, request, queryset):
        count = queryset.filter(status=Order.STATUS_PENDING).update(
            status=Order.STATUS_PAID, paid_at=timezone.now()
        )
        self.message_user(request, f"{count} order(s) marked as paid.")

    @admin.action(description="Mark selected orders as cancelled")
    def mark_cancelled(self, request, queryset):
        count = queryset.filter(status=Order.STATUS_PENDING).update(status=Order.STATUS_CANCELLED)
        self.message_user(request, f"{count} order(s) cancelled.")
