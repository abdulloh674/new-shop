from decimal import Decimal

from django.db import migrations


SAMPLE_PAIRS = (
    (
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
            'name': 'Piyoz',
            'category': 'fruit_vegetable',
            'description': 'Kundalik taomlar uchun yangi piyoz.',
            'price': Decimal('7000'),
            'unit': 'kg',
            'stock': Decimal('40'),
            'emoji': '🧅',
        },
    ),
    (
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
            'name': 'Tuxum',
            'category': 'dairy',
            'description': 'Yangi tovuq tuxumlari.',
            'price': Decimal('1600'),
            'unit': 'dona',
            'stock': Decimal('120'),
            'emoji': '🥚',
        },
    ),
    (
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
            'name': 'Patir',
            'category': 'bakery',
            'description': 'Yangi pishirilgan mazali patir non.',
            'price': Decimal('5000'),
            'unit': 'dona',
            'stock': Decimal('30'),
            'emoji': '🫓',
        },
    ),
    (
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
            'name': 'Makaron',
            'category': 'grocery',
            'description': 'Tez pishadigan sifatli makaron.',
            'price': Decimal('12000'),
            'unit': 'qadoq',
            'stock': Decimal('45'),
            'emoji': '🍝',
        },
    ),
    (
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
            'name': 'Sharbat',
            'category': 'drinks',
            'description': 'Mevali ichimlik sharbati.',
            'price': Decimal('11000'),
            'unit': 'litr',
            'stock': Decimal('28'),
            'emoji': '🧃',
        },
    ),
    (
        {
            'name': 'Shokolad',
            'category': 'sweets',
            'description': 'Choy bilan iste’mol qilish uchun shokolad.',
            'price': Decimal('9000'),
            'unit': 'dona',
            'stock': Decimal('32'),
            'emoji': '🍫',
        },
        {
            'name': 'Konfet',
            'category': 'sweets',
            'description': 'Choy uchun turli xil mazali konfetlar.',
            'price': Decimal('18000'),
            'unit': 'kg',
            'stock': Decimal('20'),
            'emoji': '🍬',
        },
    ),
)


def add_second_product_per_category(apps, schema_editor):
    Product = apps.get_model('shop', 'Product')

    for samples in SAMPLE_PAIRS:
        category = samples[0]['category']
        available = list(
            Product.objects.filter(category=category, is_available=True).order_by('pk')
        )
        selected = available[:2]

        for sample in samples:
            product, _ = Product.objects.get_or_create(
                name=sample['name'],
                defaults={**sample, 'is_available': True},
            )
            if len(selected) < 2 and product.pk not in {item.pk for item in selected}:
                selected.append(product)

        selected_ids = [product.pk for product in selected[:2]]
        Product.objects.filter(category=category).exclude(
            pk__in=selected_ids,
        ).update(is_available=False)
        Product.objects.filter(pk__in=selected_ids).update(is_available=True)


class Migration(migrations.Migration):
    dependencies = [
        ('shop', '0005_category_samples'),
    ]

    operations = [
        migrations.RunPython(
            add_second_product_per_category,
            migrations.RunPython.noop,
        ),
    ]
