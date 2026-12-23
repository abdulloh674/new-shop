from decimal import Decimal

from django.db import migrations


PRODUCTS = [
    {
        'name': 'Olma',
        'category': 'fruit_vegetable',
        'description': 'Yangi va shirin mahalliy olma.',
        'price': Decimal('18000'),
        'unit': 'kg',
        'stock': Decimal('30'),
        'emoji': '🍎',
    },
    {
        'name': 'Banan',
        'category': 'fruit_vegetable',
        'description': 'Pishgan va mazali banan.',
        'price': Decimal('24000'),
        'unit': 'kg',
        'stock': Decimal('20'),
        'emoji': '🍌',
    },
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
        'name': 'Pomidor',
        'category': 'fruit_vegetable',
        'description': 'Yangi, qizil va shirali pomidor.',
        'price': Decimal('16000'),
        'unit': 'kg',
        'stock': Decimal('25'),
        'emoji': '🍅',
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
        'name': 'Tuxum',
        'category': 'dairy',
        'description': 'Yangi tovuq tuxumlari.',
        'price': Decimal('1600'),
        'unit': 'dona',
        'stock': Decimal('120'),
        'emoji': '🥚',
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
        'name': 'Makaron',
        'category': 'grocery',
        'description': 'Tez pishadigan sifatli makaron.',
        'price': Decimal('12000'),
        'unit': 'qadoq',
        'stock': Decimal('45'),
        'emoji': '🍝',
    },
    {
        'name': 'Shakar',
        'category': 'grocery',
        'description': 'Choy va shirinliklar uchun shakar.',
        'price': Decimal('14000'),
        'unit': 'kg',
        'stock': Decimal('30'),
        'emoji': '🧂',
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
        'name': 'Sharbat',
        'category': 'drinks',
        'description': 'Mevali ichimlik sharbati.',
        'price': Decimal('11000'),
        'unit': 'litr',
        'stock': Decimal('28'),
        'emoji': '🧃',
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
]


def add_products(apps, schema_editor):
    Product = apps.get_model('shop', 'Product')
    for product in PRODUCTS:
        Product.objects.get_or_create(
            name=product['name'],
            defaults=product,
        )


def remove_unused_products(apps, schema_editor):
    Product = apps.get_model('shop', 'Product')
    seeded_names = [product['name'] for product in PRODUCTS]
    Product.objects.filter(
        name__in=seeded_names,
        orders__isnull=True,
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('shop', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(add_products, remove_unused_products),
    ]
