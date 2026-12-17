from django.contrib import admin

from .models import Category, MenuItem, Restaurant


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ("name", "restaurant", "category", "price", "is_veg", "available")
    list_filter = ("restaurant", "category", "is_veg", "available")
    list_editable = ("price", "available")
    search_fields = ("name", "description")


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "neighborhood", "rating", "eta_minutes", "active")
    list_filter = ("city", "active")
    list_editable = ("active",)
    search_fields = ("name", "city", "neighborhood", "cuisines")
    prepopulated_fields = {"slug": ("name",)}
