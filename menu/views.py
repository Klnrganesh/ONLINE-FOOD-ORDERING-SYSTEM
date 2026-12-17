from decimal import Decimal, InvalidOperation

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render

from .models import Category, MenuItem, Restaurant


def home(request):
    popular_items = (
        MenuItem.objects.filter(available=True)
        .select_related("category", "restaurant")
        .order_by("-restaurant__rating", "name")[:4]
    )
    categories = Category.objects.filter(items__available=True).distinct()[:8]
    restaurants = Restaurant.objects.filter(active=True).prefetch_related("menu_items")[:4]
    return render(
        request,
        "menu/home.html",
        {
            "popular_items": popular_items,
            "categories": categories,
            "restaurants": restaurants,
        },
    )


def menu_list(request):
    items = MenuItem.objects.filter(available=True).select_related(
        "category", "restaurant"
    )
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    food_type = request.GET.get("type", "").strip()
    sort = request.GET.get("sort", "popular")
    min_price = request.GET.get("min_price", "").strip()
    max_price = request.GET.get("max_price", "").strip()
    restaurant_slug = request.GET.get("restaurant", "").strip()
    filter_error = ""

    if query:
        items = items.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if category:
        items = items.filter(category__slug=category)
    if restaurant_slug:
        items = items.filter(restaurant__slug=restaurant_slug)
    if food_type == "veg":
        items = items.filter(is_veg=True)
    elif food_type == "nonveg":
        items = items.filter(is_veg=False)
    try:
        min_value = Decimal(min_price) if min_price else None
        max_value = Decimal(max_price) if max_price else None
        if (min_value is not None and min_value < 0) or (
            max_value is not None and max_value < 0
        ):
            raise InvalidOperation
        if min_value is not None and max_value is not None and min_value > max_value:
            filter_error = "Minimum price must not be greater than maximum price."
        else:
            if min_value is not None:
                items = items.filter(price__gte=min_value)
            if max_value is not None:
                items = items.filter(price__lte=max_value)
    except InvalidOperation:
        filter_error = "Enter a valid non-negative price range."
    if sort == "price_low":
        items = items.order_by("price", "name")
    elif sort == "price_high":
        items = items.order_by("-price", "name")

    page_obj = Paginator(items, 12).get_page(request.GET.get("page"))
    return render(
        request,
        "menu/list.html",
        {
            "page_obj": page_obj,
            "categories": Category.objects.all(),
            "restaurants": Restaurant.objects.filter(active=True),
            "filters": {
                "q": query,
                "category": category,
                "type": food_type,
                "sort": sort,
                "min_price": min_price,
                "max_price": max_price,
                "restaurant": restaurant_slug,
            },
            "filter_error": filter_error,
        },
    )
