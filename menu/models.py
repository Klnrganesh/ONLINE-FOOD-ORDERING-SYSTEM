from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Restaurant(models.Model):
    class City(models.TextChoices):
        HYDERABAD = "Hyderabad", "Hyderabad, Telangana"
        WARANGAL = "Warangal", "Warangal, Telangana"
        VIJAYAWADA = "Vijayawada", "Vijayawada, Andhra Pradesh"
        TIRUPATI = "Tirupati", "Tirupati, Andhra Pradesh"

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    city = models.CharField(max_length=30, choices=City.choices)
    neighborhood = models.CharField(max_length=80)
    cuisines = models.CharField(max_length=180)
    eta_minutes = models.PositiveSmallIntegerField(default=35)
    rating = models.DecimalField(max_digits=2, decimal_places=1, default="4.5")
    image_url = models.CharField(max_length=500, blank=True)
    description = models.CharField(max_length=180, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-rating", "name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} · {self.city}"


class Category(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(unique=True, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.PROTECT,
        related_name="menu_items",
        null=True,
        blank=True,
    )
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="items"
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    image = models.ImageField(upload_to="dishes/", blank=True)
    image_url = models.CharField(max_length=500, blank=True)
    is_veg = models.BooleanField(default=True)
    available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("menu")
