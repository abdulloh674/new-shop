from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Product(models.Model):
    class Category(models.TextChoices):
        FRUIT_VEGETABLE = 'fruit_vegetable', 'Meva va sabzavot'
        DAIRY = 'dairy', 'Sut mahsulotlari'
        BAKERY = 'bakery', 'Non va pishiriqlar'
        GROCERY = 'grocery', 'Oziq-ovqat'
        DRINKS = 'drinks', 'Ichimliklar'
        SWEETS = 'sweets', 'Shirinliklar'

    name = models.CharField(max_length=100)
    category = models.CharField(max_length=24, choices=Category.choices)
    description = models.TextField()
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    unit = models.CharField(max_length=20, default='dona')
    stock = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0'))],
    )
    sold_count = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0'),
        validators=[MinValueValidator(Decimal('0'))],
    )
    emoji = models.CharField(max_length=12, default='🛒')
    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ('category', 'name')

    def __str__(self):
        return self.name


class SaleOrder(models.Model):
    class DeliveryMethod(models.TextChoices):
        COURIER = 'courier', 'Kuryer orqali'
        PICKUP = 'pickup', 'Do‘kondan olib kelish'

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='orders',
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sale_orders',
    )
    customer_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=30)
    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    delivery_method = models.CharField(
        max_length=12,
        choices=DeliveryMethod.choices,
    )
    delivery_address = models.CharField(max_length=255, blank=True)
    checkout_id = models.UUIDField(
        null=True,
        blank=True,
        editable=False,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.product.name} — {self.quantity} {self.product.unit}'

    @property
    def total_price(self):
        return self.quantity * self.unit_price


class Courier(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'Faol', 'Faol'
        DELIVERING = 'Yetkazmoqda', 'Yetkazmoqda'
        OFFLINE = 'Dam olmoqda', 'Dam olmoqda'

    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    address = models.CharField(max_length=255, blank=True)
    transport = models.CharField(max_length=100)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    photo_url = models.URLField(blank=True)
    rating = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        default=Decimal('5.0'),
        validators=[MinValueValidator(Decimal('0'))],
    )

    class Meta:
        ordering = ('full_name',)

    def __str__(self):
        return self.full_name
