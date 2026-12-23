from django.contrib import admin

from .models import Courier, Product, SaleOrder


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock', 'sold_count', 'is_available')
    list_editable = ('price', 'stock', 'is_available')
    list_filter = ('category', 'is_available')
    readonly_fields = ('sold_count',)
    search_fields = ('name',)


@admin.register(SaleOrder)
class SaleOrderAdmin(admin.ModelAdmin):
    list_display = (
        'product',
        'customer_name',
        'phone',
        'quantity',
        'unit_price',
        'total_price',
        'delivery_method',
        'delivery_address',
        'created_at',
    )
    list_filter = ('product', 'delivery_method', 'created_at')
    list_select_related = ('product', 'customer')
    search_fields = ('customer_name', 'phone', 'product__name')
    ordering = ('-created_at', '-pk')
    list_per_page = 12
