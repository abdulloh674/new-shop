from decimal import Decimal

from django.db import migrations


SAMPLES = (
    {
        'name': 'Kartoshka',
        'category': 'fruit_vegetable',
        'description': 'Kundalik taomlar uchun yangi kartoshka.',
        'price': Decimal('6500'),
        'unit': 'kg',
        'stock': Decimal('60'),
        'emoji': '🥔',
    },
    {
        'name': 'Sut',
        'category': 'dairy',
        'description': 'Har kuni iste’mol qilish uchun yangi sut.',
        'price': Decimal('14000'),
        'unit': 'litr',
        'stock': Decimal('40'),
        'emoji': '🥛',
    },
    {
        'name': 'Non',
        'category': 'bakery',
        'description': 'Har kuni pishirilgan yumshoq non.',
        'price': Decimal('4000'),
        'unit': 'dona',
        'stock': Decimal('50'),
        'emoji': '🍞',
    },
    {
        'name': 'Guruch',
        'category': 'grocery',
        'description': 'Palov va boshqa taomlar uchun guruch.',
        'price': Decimal('22000'),
        'unit': 'kg',
        'stock': Decimal('35'),
        'emoji': '🍚',
    },
    {
        'name': 'Ichimlik suvi',
        'category': 'drinks',
        'description': 'Toza ichimlik suvi, 1.5 litr.',
        'price': Decimal('5000'),
        'unit': 'dona',
        'stock': Decimal('70'),
        'emoji': '💧',
    },
    {
        'name': 'Shokolad',
        'category': 'sweets',
        'description': 'Choy bilan iste’mol qilish uchun shokolad.',
        'price': Decimal('9000'),
        'unit': 'dona',
        'stock': Decimal('32'),
        'emoji': '🍫',
    },
)


def add_category_samples(apps, schema_editor):
    Product = apps.get_model('shop', 'Product')

    for sample in SAMPLES:
        category = sample['category']
        available = Product.objects.filter(
            category=category,
            is_available=True,
        ).order_by('pk')
        existing_available = available.first()
        if existing_available:
            available.exclude(pk=existing_available.pk).update(is_available=False)
            continue

        product, _ = Product.objects.get_or_create(
            name=sample['name'],
            defaults={**sample, 'is_available': True},
        )
        Product.objects.filter(pk=product.pk).update(is_available=True)


class Migration(migrations.Migration):
    dependencies = [
        ('shop', '0004_saleorder_customer'),
    ]

    operations = [
        migrations.RunPython(add_category_samples, migrations.RunPython.noop),
    ]
