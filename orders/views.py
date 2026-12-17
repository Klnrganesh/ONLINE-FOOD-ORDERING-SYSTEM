import json
from decimal import Decimal
from uuid import uuid4

from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from menu.models import MenuItem
from .cart import Cart
from .forms import CheckoutForm
from .models import Coupon, Order, OrderItem, Payment

def _json_error(message, status=400):
    return JsonResponse({"status": "error", "message": message}, status=status)


def _cart_payload(cart, summary):
    return {
        "count": cart.count(),
        "subtotal": str(summary["subtotal"]),
        "tax": str(summary["tax"]),
        "delivery_fee": str(summary["delivery_fee"]),
        "discount": str(summary["discount"]),
        "total": str(summary["total"]),
        "coupon_code": summary["coupon"].code if summary["coupon"] else "",
    }


@require_POST
def add_to_cart(request, item_id):
    item = get_object_or_404(MenuItem, id=item_id, available=True)
    cart = Cart(request)
    cart.add(item.id)
    return JsonResponse(
        {"count": cart.count(), "message": f"{item.name} added to cart."}
    )


@require_POST
def update_cart(request, item_id):
    try:
        payload = json.loads(request.body)
        quantity = payload.get("quantity")
    except (json.JSONDecodeError, AttributeError, TypeError):
        return _json_error("Enter a valid quantity.")

    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
        return _json_error("Enter a valid quantity.")
    if quantity > Cart.MAX_QUANTITY:
        return _json_error(f"Quantity cannot exceed {Cart.MAX_QUANTITY}.")
    item = get_object_or_404(MenuItem, id=item_id)
    cart = Cart(request)
    if quantity == 0:
        cart.remove(item.id)
    else:
        if not item.available:
            return _json_error("This dish is currently unavailable.", status=409)
        cart.set_quantity(item.id, quantity)
    summary = cart.summary()
    line_total = next(
        (
            str(line["subtotal"])
            for line in summary["lines"]
            if line["item"].id == item.id
        ),
        "0.00",
    )
    return JsonResponse({**_cart_payload(cart, summary), "line_total": line_total})


@require_POST
def remove_from_cart(request, item_id):
    cart = Cart(request)
    cart.remove(item_id)
    return JsonResponse(_cart_payload(cart, cart.summary()))


@require_POST
def apply_coupon(request):
    try:
        payload = json.loads(request.body)
        code = payload.get("code", "")
    except (json.JSONDecodeError, AttributeError, TypeError):
        return _json_error("Enter a valid coupon code.")

    if not isinstance(code, str) or not code.strip():
        return _json_error("Enter a coupon code.")
    cart = Cart(request)
    subtotal = cart.summary()["subtotal"]
    coupon = Coupon.objects.filter(code__iexact=code.strip()).first()
    if coupon is None or not coupon.is_available(subtotal):
        return _json_error(
            "That code is unavailable or your order does not meet its minimum spend."
        )
    request.session["coupon_id"] = coupon.pk
    request.session.modified = True
    summary = cart.summary()
    return JsonResponse(
        {
            "message": f"{coupon.code} applied — you saved ₹{summary['discount']}.",
            **_cart_payload(cart, summary),
        }
    )


@require_POST
def remove_coupon(request):
    request.session.pop("coupon_id", None)
    request.session.modified = True
    cart = Cart(request)
    return JsonResponse(_cart_payload(cart, cart.summary()))


def cart_detail(request):
    cart = Cart(request)
    return render(request, "orders/cart.html", {"summary": cart.summary()})


@login_required
def checkout(request):
    cart = Cart(request)
    summary = cart.summary()
    if not summary["lines"]:
        messages.info(request, "Your cart is empty. Add a dish to get started.")
        return redirect("menu")

    form = CheckoutForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        # Re-read the current prices and revalidate the coupon in the order transaction.
        with transaction.atomic():
            coupon_id = request.session.get("coupon_id")
            coupon = (
                Coupon.objects.select_for_update().filter(pk=coupon_id).first()
                if coupon_id
                else None
            )
            summary = cart.summary()
            if coupon and not coupon.is_available(summary["subtotal"]):
                request.session.pop("coupon_id", None)
                request.session.modified = True
                coupon = None
                summary = cart.summary()
            if not summary["lines"]:
                messages.error(request, "Your cart is no longer available.")
                return redirect("cart")
            order = form.save(commit=False)
            order.user = request.user
            order.subtotal = summary["subtotal"]
            order.tax = summary["tax"]
            order.delivery_fee = summary["delivery_fee"]
            order.discount = summary["discount"]
            order.coupon = coupon
            order.total = summary["total"]
            order.is_demo_order = settings.FOODIEHUB_DEMO_ORDER_FLOW
            if order.payment_method == Order.PaymentMethod.ONLINE:
                order.status = Order.Status.PAID
            order.save()
            OrderItem.objects.bulk_create(
                [
                    OrderItem(
                        order=order,
                        item=line["item"],
                        quantity=line["qty"],
                        price=line["item"].price,
                    )
                    for line in summary["lines"]
                ]
            )
            if coupon:
                coupon.uses_count += 1
                coupon.save(update_fields=["uses_count"])
            if order.payment_method == Order.PaymentMethod.ONLINE:
                Payment.objects.create(
                    order=order,
                    provider="demo",
                    transaction_id=f"DEMO-{uuid4().hex[:16].upper()}",
                    amount=order.total,
                    status=Payment.Status.SUCCESS,
                )

        if order.payment_method == Order.PaymentMethod.COD:
            cart.clear()
            messages.success(request, "Order placed! Pay cash when it arrives.")
        else:
            cart.clear()
            messages.success(
                request,
                "Demo payment completed — no real payment was taken.",
            )
        return redirect("order_success", order_id=order.id)

    return render(
        request,
        "orders/checkout.html",
        {"form": form, "summary": summary},
    )


@login_required
def order_success(request, order_id):
    order = get_object_or_404(
        Order.objects.prefetch_related("items__item"), id=order_id, user=request.user
    )
    return render(request, "orders/success.html", {"order": order})


@login_required
def order_history(request):
    orders = list(
        Order.objects.filter(user=request.user)
        .prefetch_related("items__item")
        .order_by("-created_at")
    )
    current_time = timezone.now()
    for order in orders:
        if (
            settings.FOODIEHUB_DEMO_ORDER_FLOW
            and order.is_demo_order
            and order.status
            not in (Order.Status.CANCELLED, Order.Status.DELIVERED)
        ):
            elapsed = (current_time - order.created_at).total_seconds()
            if elapsed >= 90:
                next_status = Order.Status.DELIVERED
            elif elapsed >= 55:
                next_status = Order.Status.OUT_FOR_DELIVERY
            elif elapsed >= 20:
                next_status = Order.Status.PREPARING
            else:
                next_status = order.status
            stage_order = {
                Order.Status.PENDING: 0,
                Order.Status.PAID: 0,
                Order.Status.PREPARING: 1,
                Order.Status.OUT_FOR_DELIVERY: 2,
                Order.Status.DELIVERED: 3,
            }
            if stage_order.get(next_status, 0) > stage_order.get(order.status, 0):
                order.status = next_status
                order.save(update_fields=["status"])
        current_stage = {
            Order.Status.PENDING: 0,
            Order.Status.PAID: 0,
            Order.Status.PREPARING: 1,
            Order.Status.OUT_FOR_DELIVERY: 2,
            Order.Status.DELIVERED: 3,
        }.get(order.status, -1)
        order.tracking_steps = [
            {
                "label": label,
                "complete": current_stage > index,
                "current": current_stage == index,
            }
            for index, label in enumerate(
                ["Order confirmed", "Preparing your food", "Out for delivery", "Delivered"]
            )
        ]
    return render(request, "orders/history.html", {"orders": orders})


@staff_member_required
def reports(request):
    orders = Order.objects.all()
    realized_orders = orders.filter(
        status__in=[
            Order.Status.PAID,
            Order.Status.PREPARING,
            Order.Status.OUT_FOR_DELIVERY,
            Order.Status.DELIVERED,
        ]
    )
    today = timezone.localdate()
    revenue = realized_orders.aggregate(total=Sum("total"))["total"] or Decimal("0.00")
    daily_revenue = (
        realized_orders.filter(created_at__date=today).aggregate(total=Sum("total"))[
            "total"
        ]
        or Decimal("0.00")
    )
    monthly_revenue = (
        realized_orders.filter(
            created_at__year=today.year, created_at__month=today.month
        ).aggregate(total=Sum("total"))["total"]
        or Decimal("0.00")
    )
    best_sellers = (
        OrderItem.objects.filter(order__in=orders.exclude(status=Order.Status.CANCELLED))
        .values("item__name")
        .annotate(quantity=Sum("quantity"))
        .order_by("-quantity")[:5]
    )
    return render(
        request,
        "orders/reports.html",
        {
            "order_count": orders.count(),
            "revenue": revenue,
            "daily_revenue": daily_revenue,
            "monthly_revenue": monthly_revenue,
            "status_counts": orders.values("status").annotate(count=Count("id")),
            "best_sellers": best_sellers,
        },
    )
