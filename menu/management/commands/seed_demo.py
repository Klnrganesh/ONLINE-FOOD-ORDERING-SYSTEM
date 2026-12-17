from django.core.management.base import BaseCommand

from menu.models import Category, MenuItem, Restaurant
from orders.models import Coupon


class Command(BaseCommand):
    help = "Seed a regional Andhra Pradesh and Telangana demo menu, restaurants and coupons."

    def handle(self, *args, **options):
        restaurants = {}
        restaurant_data = [
            (
                "Deccan Dum Kitchen",
                Restaurant.City.HYDERABAD,
                "Banjara Hills",
                "Hyderabadi biryani · dum specials",
                32,
                "4.8",
                "/static/images/menu/hyderabadi-chicken-biryani.jpg",
                "A demo kitchen inspired by Hyderabad's slow-cooked dum-biryani tradition.",
            ),
            (
                "Telangana Spice House",
                Restaurant.City.WARANGAL,
                "Hanamkonda",
                "Telangana curries · homestyle meals",
                38,
                "4.7",
                "/static/images/menu/gongura-curry.jpg",
                "Comforting regional plates with the bold flavours of Telangana.",
            ),
            (
                "Godavari Ruchulu",
                Restaurant.City.VIJAYAWADA,
                "Benz Circle",
                "Andhra seafood · coastal curries",
                35,
                "4.8",
                "/static/images/menu/andhra-fish-curry.jpg",
                "A sample coastal menu celebrating Andhra's seafood and spice.",
            ),
            (
                "Rayalaseema Ruchulu",
                Restaurant.City.TIRUPATI,
                "Tirupati",
                "Rayalaseema meals · tiffins · sweets",
                40,
                "4.6",
                "/static/images/menu/andhra-fish-curry.jpg",
                "Regional tiffins, meals and traditional Andhra sweets.",
            ),
        ]
        for name, city, neighborhood, cuisines, eta, rating, image_url, description in restaurant_data:
            restaurant, _ = Restaurant.objects.update_or_create(
                name=name,
                defaults={
                    "city": city,
                    "neighborhood": neighborhood,
                    "cuisines": cuisines,
                    "eta_minutes": eta,
                    "rating": rating,
                    "image_url": image_url,
                    "description": description,
                    "active": True,
                },
            )
            restaurants[name] = restaurant

        dishes = [
            (
                "Hyderabadi Classics",
                "Hyderabadi Chicken Dum Biryani",
                "Fragrant basmati, slow-cooked chicken, fried onions and dum spices.",
                "319.00",
                False,
                "Deccan Dum Kitchen",
                "/static/images/menu/hyderabadi-chicken-biryani.jpg",
            ),
            (
                "Hyderabadi Classics",
                "Hyderabadi Vegetable Dum Biryani",
                "Seasonal vegetables and aromatic basmati sealed together on dum.",
                "249.00",
                True,
                "Deccan Dum Kitchen",
                "/static/images/menu/hyderabadi-vegetable-biryani.jpg",
            ),
            (
                "Hyderabadi Classics",
                "Hyderabadi Chicken Haleem",
                "A slow-simmered, hearty speciality with warm spices and herbs.",
                "279.00",
                False,
                "Deccan Dum Kitchen",
                "/static/images/menu/hyderabadi-haleem.jpg",
            ),
            (
                "Hyderabadi Classics",
                "Double Ka Meetha",
                "A festive Hyderabadi bread pudding with saffron and toasted nuts.",
                "139.00",
                True,
                "Deccan Dum Kitchen",
                "/static/images/menu/double-ka-meetha.jpg",
            ),
            (
                "Telangana Favourites",
                "Telangana Country Chicken Curry",
                "A rustic-style chicken curry with toasted spices and fresh herbs.",
                "299.00",
                False,
                "Telangana Spice House",
                "/static/images/menu/gongura-curry.jpg",
            ),
            (
                "Telangana Favourites",
                "Sarva Pindi",
                "A savoury Telangana rice-flour pancake with peanuts and chilli.",
                "129.00",
                True,
                "Telangana Spice House",
                "/static/images/menu/andhra-thali.jpg",
            ),
            (
                "Telangana Favourites",
                "Telangana Mutton Curry",
                "Tender mutton in a peppery regional masala, made for rice or roti.",
                "369.00",
                False,
                "Telangana Spice House",
                "/static/images/menu/gongura-curry.jpg",
            ),
            (
                "Andhra Coastal Kitchen",
                "Nellore Chepala Pulusu",
                "Tangy tamarind fish curry with a coastal Andhra spice blend.",
                "329.00",
                False,
                "Godavari Ruchulu",
                "/static/images/menu/andhra-fish-curry.jpg",
            ),
            (
                "Andhra Coastal Kitchen",
                "Gongura Mutton",
                "Slow-cooked mutton with the signature tang of gongura leaves.",
                "379.00",
                False,
                "Godavari Ruchulu",
                "/static/images/menu/gongura-curry.jpg",
            ),
            (
                "Andhra Coastal Kitchen",
                "Andhra Chicken Fry",
                "Crispy, spice-crusted chicken with curry leaves and green chilli.",
                "279.00",
                False,
                "Godavari Ruchulu",
                "/static/images/menu/andhra-chicken-fry.jpg",
            ),
            (
                "Andhra Coastal Kitchen",
                "Royyala Iguru",
                "Prawns simmered in a rich, onion-forward Andhra masala.",
                "349.00",
                False,
                "Godavari Ruchulu",
                "/static/images/menu/andhra-fish-curry.jpg",
            ),
            (
                "Andhra Coastal Kitchen",
                "Gutti Vankaya Kura",
                "Baby eggplants stuffed with a fragrant peanut and sesame masala.",
                "229.00",
                True,
                "Godavari Ruchulu",
                "/static/images/menu/andhra-fish-curry.jpg",
            ),
            (
                "Tiffins & Snacks",
                "Pesarattu with Ginger Chutney",
                "A crisp green-gram dosa served with a bright ginger chutney.",
                "149.00",
                True,
                "Rayalaseema Ruchulu",
                "/static/images/menu/andhra-thali.jpg",
            ),
            (
                "Tiffins & Snacks",
                "Punugulu with Coconut Chutney",
                "Golden, fluffy Andhra fritters with a fresh coconut chutney.",
                "119.00",
                True,
                "Rayalaseema Ruchulu",
                "/static/images/menu/punugulu.jpg",
            ),
            (
                "Tiffins & Snacks",
                "Andhra Mirchi Bajji",
                "Green chillies in a crisp gram-flour coating, served with onions.",
                "109.00",
                True,
                "Rayalaseema Ruchulu",
                "/static/images/menu/punugulu.jpg",
            ),
            (
                "Tiffins & Snacks",
                "Andhra Veg Meals",
                "A generous sample thali with rice, seasonal sides and pickles.",
                "229.00",
                True,
                "Rayalaseema Ruchulu",
                "/static/images/menu/andhra-fish-curry.jpg",
            ),
            (
                "Sweets & Desserts",
                "Qubani Ka Meetha",
                "A classic Hyderabadi apricot dessert with a delicate nut garnish.",
                "159.00",
                True,
                "Deccan Dum Kitchen",
                "/static/images/menu/double-ka-meetha.jpg",
            ),
            (
                "Sweets & Desserts",
                "Pootharekulu",
                "Delicate Andhra paper sweet layered with ghee and jaggery.",
                "99.00",
                True,
                "Rayalaseema Ruchulu",
                "/static/images/menu/double-ka-meetha.jpg",
            ),
        ]

        legacy_names = {
            "Smoky Paneer Tikka Bowl",
            "Classic Crispy Chicken Burger",
            "Garden Pesto Pasta",
            "Slow-Cooked Butter Chicken",
            "Loaded Masala Fries",
            "Crispy Corn & Chilli",
            "Chicken Pepper Bites",
            "Avocado Crunch Salad",
            "Rainbow Buddha Bowl",
            "Warm Chocolate Brownie",
            "Mango Cheesecake Cup",
        }
        removed = 0
        for item in MenuItem.objects.filter(name__in=legacy_names):
            if item.orderitem_set.exists():
                item.available = False
                item.save(update_fields=["available"])
            else:
                item.delete()
                removed += 1

        created = 0
        for category_name, name, description, price, is_veg, restaurant_name, image_url in dishes:
            category, _ = Category.objects.get_or_create(name=category_name)
            _, was_created = MenuItem.objects.update_or_create(
                name=name,
                defaults={
                    "category": category,
                    "restaurant": restaurants[restaurant_name],
                    "description": description,
                    "price": price,
                    "is_veg": is_veg,
                    "available": True,
                    "image_url": image_url,
                },
            )
            created += int(was_created)

        legacy_categories = ["Mains", "Small plates", "Fresh & light", "Sweet treats"]
        Category.objects.filter(name__in=legacy_categories, items__isnull=True).delete()

        coupon_data = [
            ("TASTY20", Coupon.DiscountType.PERCENT, "20.00", "299.00", "100.00"),
            ("WELCOME50", Coupon.DiscountType.FIXED, "50.00", "399.00", None),
            ("FREESHIP", Coupon.DiscountType.FREE_DELIVERY, "0.00", "199.00", None),
        ]
        for code, discount_type, value, minimum, cap in coupon_data:
            Coupon.objects.update_or_create(
                code=code,
                defaults={
                    "discount_type": discount_type,
                    "discount_value": value,
                    "minimum_order": minimum,
                    "max_discount": cap,
                    "active": True,
                    "max_uses": None,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Regional demo menu ready: {created} dishes added, "
                f"{len(restaurants)} restaurants, 3 coupons "
                f"({removed} old demo dishes removed)."
            )
        )
