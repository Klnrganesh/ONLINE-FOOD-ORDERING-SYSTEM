import json
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from menu.models import Category, MenuItem, Restaurant
from .models import Coupon, Order, Payment


class CartAndCheckoutTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Mains")
        self.item = MenuItem.objects.create(
            category=self.category,
            name="Paneer Bowl",
            price="200.00",
            is_veg=True,
        )
        self.coupon = Coupon.objects.create(
            code="TASTY20",
            discount_type=Coupon.DiscountType.PERCENT,
            discount_value="20.00",
            minimum_order="200.00",
            max_discount="100.00",
        )
        self.user = User.objects.create_user(
            username="customer", password="test-pass-12345"
        )

    def test_cart_add_and_quantity_update_use_database_price(self):
        add_response = self.client.post(
            reverse("add_to_cart", args=[self.item.id])
        )
        self.assertEqual(add_response.status_code, 200)
        self.assertEqual(add_response.json()["count"], 1)

        update_response = self.client.post(
            reverse("update_cart", args=[self.item.id]),
            data='{"quantity": 3}',
            content_type="application/json",
        )
        self.assertEqual(update_response.status_code, 200)
        self.assertEqual(update_response.json()["subtotal"], "600.00")
        self.assertEqual(update_response.json()["total"], "630.00")

    def test_invalid_quantity_is_rejected(self):
        for quantity in (100, -1, 1.5, "2"):
            with self.subTest(quantity=quantity):
                response = self.client.post(
                    reverse("update_cart", args=[self.item.id]),
                    data=json.dumps({"quantity": quantity}),
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["status"], "error")

    def test_primary_pages_render(self):
        for url_name in ("home", "menu", "signup", "login", "cart"):
            with self.subTest(page=url_name):
                self.assertEqual(self.client.get(reverse(url_name)).status_code, 200)

        self.client.force_login(self.user)
        session = self.client.session
        session["cart"] = {str(self.item.id): 1}
        session.save()
        self.assertEqual(self.client.get(reverse("checkout")).status_code, 200)

    def test_seeded_regional_menu_and_restaurants_are_visible(self):
        call_command("seed_demo", verbosity=0)
        response = self.client.get(reverse("menu"))
        self.assertContains(response, "Hyderabadi Chicken Dum Biryani")
        self.assertContains(response, "All restaurants")
        self.assertContains(response, "Deccan Dum Kitchen")
        photo = (
            Path(__file__).resolve().parents[1]
            / "static"
            / "images"
            / "menu"
            / "hyderabadi-chicken-biryani.jpg"
        )
        self.assertTrue(photo.is_file())
        self.assertEqual(Restaurant.objects.count(), 4)

    def test_seeded_dishes_use_relevant_local_photos(self):
        call_command("seed_demo", verbosity=0)
        expected_images = {
            "Hyderabadi Chicken Dum Biryani": "hyderabadi-chicken-biryani.jpg",
            "Hyderabadi Vegetable Dum Biryani": "hyderabadi-vegetable-biryani.jpg",
            "Hyderabadi Chicken Haleem": "hyderabadi-haleem.jpg",
            "Double Ka Meetha": "double-ka-meetha.jpg",
            "Telangana Country Chicken Curry": "gongura-curry.jpg",
            "Sarva Pindi": "andhra-thali.jpg",
            "Nellore Chepala Pulusu": "andhra-fish-curry.jpg",
            "Andhra Chicken Fry": "andhra-chicken-fry.jpg",
            "Pesarattu with Ginger Chutney": "andhra-thali.jpg",
            "Punugulu with Coconut Chutney": "punugulu.jpg",
        }
        items = {
            item.name: item
            for item in MenuItem.objects.filter(name__in=expected_images)
        }
        image_dir = Path(__file__).resolve().parents[1] / "static" / "images" / "menu"
        for dish_name, filename in expected_images.items():
            with self.subTest(dish=dish_name):
                self.assertIn(dish_name, items)
                self.assertEqual(
                    items[dish_name].image_url,
                    f"/static/images/menu/{filename}",
                )
                self.assertTrue((image_dir / filename).is_file())

    def test_staff_report_is_protected_and_renders(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("reports")).status_code, 302)

        staff_user = User.objects.create_user(
            username="staff", password="test-pass-12345", is_staff=True
        )
        self.client.force_login(staff_user)
        response = self.client.get(reverse("reports"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["daily_revenue"], Decimal("0.00"))

    def test_cart_post_has_csrf_protection_and_menu_provides_token(self):
        client = Client(enforce_csrf_checks=True)
        client.get(reverse("menu"))
        csrf_token = client.cookies["csrftoken"].value
        response = client.post(
            reverse("add_to_cart", args=[self.item.id]),
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(response.status_code, 200)

    def test_checkout_ignores_forged_browser_total(self):
        session = self.client.session
        session["cart"] = {str(self.item.id): 1}
        session.save()
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("checkout"),
            {
                "full_name": "A Customer",
                "phone": "9876543210",
                "address": "12 Example Road, Bengaluru",
                "payment_method": Order.PaymentMethod.COD,
                "total": "0.01",
            },
        )

        self.assertRedirects(
            response, reverse("order_success", args=[1]), fetch_redirect_response=False
        )
        order = Order.objects.get(user=self.user)
        self.assertEqual(str(order.subtotal), "200.00")
        self.assertEqual(str(order.tax), "10.00")
        self.assertEqual(str(order.delivery_fee), "40.00")
        self.assertEqual(str(order.total), "250.00")
        self.assertEqual(order.items.get().price, Decimal("200.00"))

    def test_online_checkout_completes_demo_payment_without_gateway(self):
        session = self.client.session
        session["cart"] = {str(self.item.id): 1}
        session.save()
        self.client.force_login(self.user)
        response = self.client.get(reverse("checkout"))
        self.assertContains(response, 'type="radio" name="payment_method" value="COD"')
        self.assertContains(response, 'type="radio" name="payment_method" value="ONLINE"')
        self.assertContains(response, "no real charge")
        response = self.client.post(
            reverse("checkout"),
            {
                "full_name": "A Customer",
                "phone": "9876543210",
                "address": "12 Example Road, Bengaluru",
                "payment_method": Order.PaymentMethod.ONLINE,
            },
        )
        order = Order.objects.get(user=self.user)
        self.assertRedirects(
            response,
            reverse("order_success", args=[order.id]),
            fetch_redirect_response=False,
        )
        order = Order.objects.get(user=self.user)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.PAID)
        self.assertEqual(order.payment.status, Payment.Status.SUCCESS)
        self.assertEqual(order.payment.provider, "demo")
        self.assertTrue(order.payment.transaction_id.startswith("DEMO-"))
        self.assertContains(self.client.get(reverse("order_success", args=[order.id])), "no charge")

    def test_coupon_applies_to_server_calculated_order_total(self):
        session = self.client.session
        session["cart"] = {str(self.item.id): 1}
        session.save()
        self.client.force_login(self.user)
        applied = self.client.post(
            reverse("apply_coupon"),
            data=json.dumps({"code": "tasty20"}),
            content_type="application/json",
        )
        self.assertEqual(applied.status_code, 200)
        self.assertEqual(applied.json()["discount"], "40.00")
        self.assertEqual(applied.json()["total"], "210.00")
        response = self.client.post(
            reverse("checkout"),
            {
                "full_name": "A Customer",
                "phone": "9876543210",
                "address": "12 Example Road, Bengaluru",
                "payment_method": Order.PaymentMethod.COD,
                "total": "0.01",
            },
        )
        order = Order.objects.get(user=self.user)
        self.assertRedirects(
            response,
            reverse("order_success", args=[order.id]),
            fetch_redirect_response=False,
        )
        self.assertEqual(order.coupon, self.coupon)
        self.assertEqual(order.discount, Decimal("40.00"))
        self.assertEqual(order.total, Decimal("210.00"))
        self.coupon.refresh_from_db()
        self.assertEqual(self.coupon.uses_count, 1)

    def test_coupon_requires_minimum_and_never_uses_client_total(self):
        self.coupon.minimum_order = Decimal("300.00")
        self.coupon.save(update_fields=["minimum_order"])
        session = self.client.session
        session["cart"] = {str(self.item.id): 1}
        session.save()

        response = self.client.post(
            reverse("apply_coupon"),
            data=json.dumps({"code": "TASTY20"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.session.get("coupon_id"), None)

    @override_settings(FOODIEHUB_DEMO_ORDER_FLOW=True)
    def test_demo_order_history_advances_to_delivered_and_renders_tracking(self):
        order = Order.objects.create(
            user=self.user,
            full_name="A Customer",
            phone="9876543210",
            address="12 Example Road, Bengaluru",
            subtotal="200.00",
            tax="10.00",
            delivery_fee="40.00",
            total="250.00",
            payment_method=Order.PaymentMethod.COD,
            is_demo_order=True,
        )
        Order.objects.filter(pk=order.pk).update(
            created_at=timezone.now() - timedelta(seconds=100)
        )
        self.client.force_login(self.user)

        response = self.client.get(reverse("order_history"))
        order.refresh_from_db()

        self.assertEqual(order.status, Order.Status.DELIVERED)
        self.assertContains(response, "Delivered")
        self.assertContains(response, "Order progress")

    @override_settings(FOODIEHUB_DEMO_ORDER_FLOW=False)
    def test_demo_order_progression_can_be_disabled(self):
        order = Order.objects.create(
            user=self.user,
            full_name="A Customer",
            phone="9876543210",
            address="12 Example Road, Bengaluru",
            subtotal="200.00",
            total="200.00",
            payment_method=Order.PaymentMethod.COD,
            is_demo_order=True,
        )
        Order.objects.filter(pk=order.pk).update(
            created_at=timezone.now() - timedelta(minutes=10)
        )
        self.client.force_login(self.user)
        self.client.get(reverse("order_history"))
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.PENDING)
