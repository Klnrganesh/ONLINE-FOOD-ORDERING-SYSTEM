from django.contrib import admin

from .models import Coupon, Order, OrderItem, Payment


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("item", "quantity", "price")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "total", "payment_method", "status", "is_demo_order", "created_at")
    list_filter = ("status", "payment_method", "created_at")
    search_fields = ("id", "user__username", "full_name", "phone")
    list_editable = ("status", "is_demo_order")
    inlines = [OrderItemInline]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("order", "amount", "status", "provider", "transaction_id", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("transaction_id", "order__id")
    readonly_fields = (
        "order",
        "provider",
        "transaction_id",
        "amount",
        "status",
        "created_at",
    )


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ("code", "discount_type", "discount_value", "minimum_order", "active", "uses_count")
    list_filter = ("discount_type", "active")
    search_fields = ("code",)
    readonly_fields = ("uses_count",)
