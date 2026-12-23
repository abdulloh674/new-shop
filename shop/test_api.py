import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import Client, TestCase

from .models import Product, SaleOrder


class StoreApiTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='api-customer',
            password='M0ch@1234Long',
        )
        self.product = Product.objects.create(
            name='API sut',
            category=Product.Category.DAIRY,
            description='Yangi sut.',
            price=Decimal('2500'),
            stock=Decimal('5'),
        )
        self.client.force_login(self.user)

    def test_product_catalog_is_public_and_returns_category_label(self):
        client = Client()

        response = client.get('/api/products/')

        self.assertEqual(response.status_code, 200)
        product = next(item for item in response.json() if item['name'] == 'API sut')
        self.assertEqual(product['category_label'], 'Sut mahsulotlari')

    def test_checkout_creates_order_and_decrements_stock(self):
        add_response = self.client.post(
            '/api/cart/',
            data=json.dumps({'product_id': self.product.pk, 'quantity': '2'}),
            content_type='application/json',
        )
        self.assertEqual(add_response.status_code, 200)
        self.assertEqual(
            Decimal(str(add_response.json()['items'][0]['quantity'])),
            Decimal('2'),
        )

        response = self.client.post(
            '/api/orders/checkout/',
            data=json.dumps(
                {
                    'customer_name': 'Ali Valiyev',
                    'phone': '+998901234567',
                    'delivery_method': 'courier',
                    'delivery_address': 'Toshkent, Chilonzor',
                }
            ),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]['product']['name'], 'API sut')
        self.assertEqual(SaleOrder.objects.get().customer, self.user)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, Decimal('3'))
        self.assertEqual(self.product.sold_count, Decimal('2'))
        self.assertEqual(self.client.get('/api/cart/').json()['items'], [])

    def test_courier_checkout_requires_address_and_preserves_cart(self):
        self.client.post(
            '/api/cart/',
            data=json.dumps({'product_id': self.product.pk, 'quantity': '1'}),
            content_type='application/json',
        )

        response = self.client.post(
            '/api/orders/checkout/',
            data=json.dumps(
                {
                    'customer_name': 'Ali Valiyev',
                    'phone': '+998901234567',
                    'delivery_method': 'courier',
                }
            ),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('delivery_address', response.json())
        self.assertEqual(SaleOrder.objects.count(), 0)
        self.assertEqual(len(self.client.get('/api/cart/').json()['items']), 1)

    def test_only_users_with_order_permission_can_read_admin_orders(self):
        denied = self.client.get('/api/admin/orders/')
        self.assertEqual(denied.status_code, 403)

        admin = get_user_model().objects.create_superuser(
            username='api-admin',
            password='M0ch@1234Long',
        )
        self.client.force_login(admin)

        allowed = self.client.get('/api/admin/orders/')

        self.assertEqual(allowed.status_code, 200)
        self.assertEqual(allowed.json(), [])

    def test_api_login_sets_session_after_csrf_handshake(self):
        client = Client(enforce_csrf_checks=True)
        client.get('/api/csrf/')
        csrf_token = client.cookies['csrftoken'].value

        response = client.post(
            '/api/auth/login/',
            data=json.dumps(
                {'username': 'api-customer', 'password': 'M0ch@1234Long'}
            ),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(client.get('/api/auth/me/').json()['username'], 'api-customer')

    def test_registration_creates_account_and_authenticates_session(self):
        client = Client()

        response = client.post(
            '/api/auth/register/',
            data=json.dumps(
                {
                    'username': 'new-api-customer',
                    'first_name': 'Malika',
                    'email': 'malika@example.com',
                    'password': 'VeryStrong!2026ShopPass',
                }
            ),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['first_name'], 'Malika')
        self.assertEqual(client.get('/api/auth/me/').json()['username'], 'new-api-customer')
