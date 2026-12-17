from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings

from menu.models import MenuItem
from .models import Coupon


class Cart:
    SESSION_KEY = "cart"
    MAX_QUANTITY = 99

    def __init__(self, request):
        self.session = request.session
        self.data = self.session.setdefault(self.SESSION_KEY, {})
        self._normalize()

    def _normalize(self):
        if not isinstance(self.data, dict):
            self.data = {}
            self.session[self.SESSION_KEY] = self.data
            self.session.modified = True
            return
        cleaned = {}
        for item_id, quantity in self.data.items():
            try:
                parsed_id = int(item_id)
                parsed_quantity = int(quantity)
            except (TypeError, ValueError):
                continue
            if parsed_id > 0 and 1 <= parsed_quantity <= self.MAX_QUANTITY:
                cleaned[str(parsed_id)] = parsed_quantity
        if cleaned != self.data:
            self.session[self.SESSION_KEY] = cleaned
            self.session.modified = True
        self.data = cleaned

    def add(self, item_id, quantity=1):
        key = str(item_id)
        self.data[key] = min(self.data.get(key, 0) + quantity, self.MAX_QUANTITY)
        self.session[self.SESSION_KEY] = self.data
        self.session.modified = True

    def set_quantity(self, item_id, quantity):
        key = str(item_id)
        if quantity <= 0:
            self.remove(item_id)
            return
        if quantity > self.MAX_QUANTITY:
            raise ValueError(f"Quantity cannot exceed {self.MAX_QUANTITY}.")
        self.data[key] = quantity
        self.session[self.SESSION_KEY] = self.data
        self.session.modified = True

    def remove(self, item_id):
        self.data.pop(str(item_id), None)
        self.session[self.SESSION_KEY] = self.data
        self.session.modified = True

    def lines(self):
        items = MenuItem.objects.filter(
            id__in=self.data.keys(), available=True
        ).select_related("category")
        available_ids = set()
        lines = [
            {
                "item": item,
                "qty": self.data[str(item.id)],
                "subtotal": item.price * self.data[str(item.id)],
            }
            for item in items
        ]
        available_ids.update(str(line["item"].id) for line in lines)
        stale_ids = set(self.data) - available_ids
        if stale_ids:
            for item_id in stale_ids:
                self.data.pop(item_id, None)
            self.session[self.SESSION_KEY] = self.data
            self.session.modified = True
        return lines

    def count(self):
        return sum(line["qty"] for line in self.lines())

    def summary(self):
        lines = self.lines()
        subtotal = sum((line["subtotal"] for line in lines), Decimal("0.00"))
        tax_rate = Decimal(str(settings.FOODIEHUB_TAX_RATE))
        tax = (subtotal * tax_rate).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        fee = Decimal(str(settings.FOODIEHUB_DELIVERY_FEE))
        threshold = Decimal(str(settings.FOODIEHUB_FREE_DELIVERY_THRESHOLD))
        delivery_fee = Decimal("0.00") if subtotal == 0 or subtotal >= threshold else fee
        coupon = None
        coupon_id = self.session.get("coupon_id")
        if coupon_id:
            coupon = Coupon.objects.filter(pk=coupon_id).first()
            if coupon is None or not coupon.is_available(subtotal):
                coupon = None
                self.session.pop("coupon_id", None)
                self.session.modified = True
        discount = Decimal("0.00")
        if coupon:
            discount = coupon.discount_for(subtotal, delivery_fee).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        return {
            "lines": lines,
            "subtotal": subtotal,
            "tax": tax,
            "delivery_fee": delivery_fee,
            "discount": discount,
            "coupon": coupon,
            "total": max(Decimal("0.00"), subtotal + tax + delivery_fee - discount),
        }

    def clear(self):
        self.session[self.SESSION_KEY] = {}
        self.session.pop("coupon_id", None)
        self.data = {}
        self.session.modified = True
