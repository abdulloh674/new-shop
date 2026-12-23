from decimal import Decimal

from django.db import migrations


HIDE_NAMES = [
    'Olma',
    'Banan',
    'Pomidor',
    'Sut',
    'Tuxum',
    'Non',
    'Guruch',
    'Makaron',
    'Shakar',
    'Ichimlik suvi',
    'Sharbat',
    'Shokolad',
]


def set_initial_catalog(apps, schema_editor):
    Product = apps.get_model('shop', 'Product')
    Product.objects.filter(name__in=HIDE_NAMES).update(is_available=False)
    Product.objects.get_or_create(
        name='Piyoz',
        defaults={
            'category': 'fruit_vegetable',
            'description': 'Kundalik taomlar uchun yangi piyoz.',
            'price': Decimal('7000'),
            'unit': 'kg',
            'stock': Decimal('40'),
            'sold_count': Decimal('0'),
            'emoji': '🧅',
            'is_available': True,
        },
    )
    Product.objects.filter(name='Kartoshka').update(is_available=True)


def restore_initial_catalog(apps, schema_editor):
    Product = apps.get_model('shop', 'Product')
    Product.objects.filter(name__in=HIDE_NAMES).update(is_available=True)
    Product.objects.filter(name='Piyoz', orders__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('shop', '0002_seed_grocery_products'),
    ]

    operations = [
        migrations.RunPython(set_initial_catalog, restore_initial_catalog),
    ]
