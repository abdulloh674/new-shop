from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Product, SaleOrder


class AccountViewsTests(TestCase):
    def test_header_shows_member_count_and_account_links(self):
        response = self.client.get(
            reverse('shop:sales_home'),
            follow=True,
        )

        self.assertRedirects(
            response,
            f"{reverse('shop:register')}?next={reverse('shop:sales_home')}",
        )
        self.assertContains(response, '<strong>0</strong> a’zo')
        self.assertContains(response, reverse('shop:login'))
        self.assertContains(response, reverse('shop:register'))

    def test_registration_creates_customer_account_and_redirects_to_store(self):
        response = self.client.post(
            reverse('shop:register'),
            {
                'username': 'amina-shopper',
                'first_name': 'Amina',
                'email': 'amina@example.com',
                'password1': 'M0ch@1234Long',
                'password2': 'M0ch@1234Long',
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('shop:sales_home'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        user = get_user_model().objects.get()
        self.assertEqual(user.username, 'amina-shopper')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_staff_homepage_shows_admin_panel_instead_of_order_counter(self):
        admin_user = get_user_model().objects.create_superuser(
            username='store-admin',
            password='M0ch@1234Long',
        )
        self.client.force_login(admin_user)

        response = self.client.get(reverse('shop:sales_home'))

        self.assertContains(response, reverse('shop:admin_dashboard'))
        self.assertContains(response, 'Buyurtmalarni ko‘rish')
        self.assertNotContains(response, '⚙️')
        self.assertNotContains(response, 'counter-order-count')

    def test_staff_can_manage_customer_orders_in_admin(self):
        admin_user = get_user_model().objects.create_superuser(
            username='orders-admin',
            password='M0ch@1234Long',
        )
        product = Product.objects.create(
            name='Admin mahsuloti',
            category=Product.Category.GROCERY,
            description='Admin sinovi.',
            price=Decimal('5000'),
            stock=Decimal('5'),
        )
        SaleOrder.objects.create(
            product=product,
            customer_name='Admin Test',
            phone='+998901234567',
            quantity=Decimal('2'),
            unit_price=product.price,
            delivery_method=SaleOrder.DeliveryMethod.PICKUP,
        )
        self.client.force_login(admin_user)

        response = self.client.get(reverse('shop:admin_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Admin mahsuloti')
        self.assertContains(response, '+998901234567')
        self.assertContains(response, 'order-swiper-track')
        self.assertContains(response, 'order-card')
        self.assertContains(response, 'admin-dashboard.css')
        self.assertContains(response, 'admin-dashboard.js')
        self.assertContains(
            response,
            reverse(
                'admin:shop_saleorder_change',
                args=(SaleOrder.objects.get().pk,),
            ),
        )
        django_admin_response = self.client.get(
            reverse('admin:shop_saleorder_changelist')
        )
        self.assertEqual(django_admin_response.status_code, 200)

    def test_staff_order_updates_endpoint_returns_latest_order_id(self):
        admin_user = get_user_model().objects.create_superuser(
            username='live-orders-admin',
            password='M0ch@1234Long',
        )
        product = Product.objects.create(
            name='Yangi buyurtma',
            category=Product.Category.GROCERY,
            description='Yangilanish sinovi.',
            price=Decimal('5000'),
            stock=Decimal('5'),
        )
        order = SaleOrder.objects.create(
            product=product,
            customer_name='Yangi mijoz',
            phone='+998901234567',
            quantity=Decimal('1'),
            unit_price=product.price,
            delivery_method=SaleOrder.DeliveryMethod.PICKUP,
        )
        self.client.force_login(admin_user)

        response = self.client.get(reverse('shop:admin_order_updates'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'latest_order_id': order.pk})

    def test_customer_cannot_open_admin_dashboard(self):
        user = get_user_model().objects.create_user(
            username='regular-customer',
            password='M0ch@1234Long',
        )
        self.client.force_login(user)

        response = self.client.get(reverse('shop:admin_dashboard'))

        self.assertEqual(response.status_code, 302)

    def test_staff_without_order_permission_cannot_open_admin_dashboard(self):
        staff_user = get_user_model().objects.create_user(
            username='limited-staff',
            password='M0ch@1234Long',
            is_staff=True,
        )
        self.client.force_login(staff_user)

        response = self.client.get(reverse('shop:admin_dashboard'))

        self.assertEqual(response.status_code, 403)

    def test_login_shows_account_name_and_delete_action(self):
        user = get_user_model().objects.create_user(
            username='ali-shopper',
            first_name='Ali',
            password='M0ch@1234Long',
        )
        response = self.client.post(
            reverse('shop:login'),
            {'username': user.username, 'password': 'M0ch@1234Long'},
            follow=True,
        )

        self.assertRedirects(response, reverse('shop:sales_home'))
        self.assertContains(response, 'Salom, Ali')
        self.assertContains(response, 'Delete')
        self.assertContains(response, reverse('shop:delete_account'))
        self.assertNotContains(response, 'Chiqish')

    def test_account_delete_requires_confirmation_and_preserves_order_history(self):
        user = get_user_model().objects.create_user(
            username='delete-customer',
            password='M0ch@1234Long',
        )
        self.client.force_login(user)
        product = Product.objects.create(
            name='Buyurtma mahsuloti',
            category=Product.Category.GROCERY,
            description='Test mahsuloti.',
            price=Decimal('5000'),
            stock=Decimal('5'),
        )
        order = SaleOrder.objects.create(
            product=product,
            customer=user,
            customer_name='Delete Customer',
            phone='+998901234568',
            quantity=Decimal('1'),
            unit_price=product.price,
            delivery_method=SaleOrder.DeliveryMethod.PICKUP,
        )

        confirmation = self.client.get(reverse('shop:delete_account'))
        self.assertEqual(confirmation.status_code, 200)
        self.assertContains(confirmation, 'Ha, o‘chirish')
        self.assertContains(confirmation, 'Bekor qilish')
        self.assertTrue(get_user_model().objects.filter(pk=user.pk).exists())

        response = self.client.post(
            reverse('shop:delete_account'),
            follow=True,
        )

        self.assertRedirects(response, reverse('shop:register'))
        self.assertFalse(get_user_model().objects.filter(pk=user.pk).exists())
        order.refresh_from_db()
        self.assertIsNone(order.customer)

    def test_anonymous_customer_is_sent_to_registration_before_store(self):
        response = self.client.get(reverse('shop:product_detail', args=(1,)))

        self.assertRedirects(
            response,
            f"{reverse('shop:register')}?next=/products/1/",
        )


class InitialCatalogTests(TestCase):
    def test_two_products_are_available_for_each_category(self):
        products = Product.objects.filter(is_available=True)
        categories = set(products.values_list('category', flat=True))

        self.assertSetEqual(
            categories,
            {category for category, _ in Product.Category.choices},
        )
        for category, _ in Product.Category.choices:
            self.assertEqual(products.filter(category=category).count(), 2)


class StoreViewsTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='store-customer',
            password='M0ch@1234Long',
        )
        self.client.force_login(self.user)
        self.product = Product.objects.create(
            name='Sut',
            category=Product.Category.DAIRY,
            description='Yangi sut, 1 litr.',
            price=Decimal('2500'),
            unit='dona',
            stock=Decimal('10'),
            emoji='🥛',
        )

    def add_to_cart(self, product=None, quantity='1'):
        product = product or self.product
        return self.client.post(
            reverse('shop:product_detail', args=(product.pk,)),
            {
                'quantity': quantity,
                'customer_name': 'Ali Valiyev',
                'phone': '+998901234567',
                'delivery_method': SaleOrder.DeliveryMethod.PICKUP,
                'delivery_address': '',
            },
        )

    def checkout_data(self, delivery_method=SaleOrder.DeliveryMethod.PICKUP, address=''):
        return {
            'action': 'checkout',
            'customer_name': 'Ali Valiyev',
            'phone': '+998901234567',
            'delivery_method': delivery_method,
            'delivery_address': address,
        }

    def test_sales_page_lists_products_and_confirmed_order_count(self):
        response = self.client.get(reverse('shop:sales_home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sut')
        self.assertContains(
            response,
            reverse('shop:product_detail', args=(self.product.pk,)),
        )
        self.assertContains(response, '<span class="counter-order-count">0</span>')

    def test_sales_page_category_navigation_filters_and_opens_matching_products(self):
        grocery_product = Product.objects.create(
            name='Guruch',
            category=Product.Category.GROCERY,
            description='Oq guruch.',
            price=Decimal('12000'),
            stock=Decimal('8'),
        )

        response = self.client.get(
            reverse('shop:sales_home'),
            {'category': Product.Category.GROCERY},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['selected_category'], Product.Category.GROCERY)
        self.assertEqual(
            response.context['selected_category_label'],
            Product.Category.GROCERY.label,
        )
        self.assertIn(grocery_product, response.context['featured_products'])
        self.assertTrue(
            all(
                product.category == Product.Category.GROCERY
                for product in response.context['featured_products']
            )
        )
        self.assertContains(
            response,
            f'{reverse("shop:sales_home")}?category=grocery#popular-products',
        )
        self.assertContains(response, 'aria-current="page"')

    def test_all_products_navigation_displays_full_catalog(self):
        Product.objects.create(
            name='Guruch',
            category=Product.Category.GROCERY,
            description='Oq guruch.',
            price=Decimal('12000'),
            stock=Decimal('8'),
        )

        response = self.client.get(reverse('shop:sales_home'), {'all': '1'})

        self.assertTrue(response.context['show_all_products'])
        self.assertEqual(
            response.context['featured_products'],
            list(
                Product.objects.filter(is_available=True).order_by(
                    '-sold_count',
                    'name',
                )
            ),
        )

    def test_sales_page_shows_todays_purchases_and_daily_products(self):
        SaleOrder.objects.create(
            product=self.product,
            customer=self.user,
            customer_name='Store Customer',
            phone='+998901234567',
            quantity=Decimal('2'),
            unit_price=Decimal('2500'),
            delivery_method=SaleOrder.DeliveryMethod.PICKUP,
        )

        response = self.client.get(reverse('shop:sales_home'))

        self.assertEqual(response.context['daily_quantity'], Decimal('2'))
        self.assertEqual(response.context['daily_total'], Decimal('5000'))
        self.assertEqual(len(response.context['daily_orders']), 1)
        self.assertEqual(len(response.context['daily_products']), 3)
        self.assertContains(response, 'Kunlik xaridlar')
        self.assertContains(response, 'Bugungi xaridlaringiz hisoblandi.')
        self.assertContains(response, '5000')

    def test_home_hero_carousel_renders_slides_and_navigation_controls(self):
        response = self.client.get(reverse('shop:sales_home'))
        page = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(page.count('aria-roledescription="slide"'), 3)
        self.assertContains(response, 'data-hero-previous')
        self.assertContains(response, 'data-hero-next')
        self.assertEqual(page.count('data-hero-dot='), 3)

    def test_sales_page_summary_shows_only_latest_order_quantity(self):
        onion = Product.objects.create(
            name='Piyoz',
            category=Product.Category.FRUIT_VEGETABLE,
            description='Yangi piyoz.',
            price=Decimal('3000'),
            unit='kg',
            stock=Decimal('20'),
        )
        potato = Product.objects.create(
            name='Kartoshka',
            category=Product.Category.FRUIT_VEGETABLE,
            description='Yangi kartoshka.',
            price=Decimal('6500'),
            unit='kg',
            stock=Decimal('20'),
        )
        for product, quantity in (
            (onion, Decimal('2')),
            (onion, Decimal('1.5')),
            (potato, Decimal('4')),
        ):
            SaleOrder.objects.create(
                product=product,
                customer=self.user,
                customer_name='Store Customer',
                phone='+998901234567',
                quantity=quantity,
                unit_price=product.price,
                delivery_method=SaleOrder.DeliveryMethod.PICKUP,
            )

        response = self.client.get(reverse('shop:sales_home'))

        self.assertContains(response, 'Oxirgi buyurtma miqdori')
        self.assertNotContains(response, 'Mahsulotlar bo‘yicha jami')
        self.assertNotContains(response, 'product-order-summary')
        self.assertEqual(response.context['latest_order'].product, potato)
        self.assertEqual(
            response.context['latest_order'].quantity,
            Decimal('4'),
        )

    def test_sales_page_groups_products_by_category(self):
        response = self.client.get(reverse('shop:sales_home'))

        expected_categories = [
            label
            for value, label in Product.Category.choices
            for _product in Product.objects.filter(
                category=value,
                is_available=True,
            )
        ]
        displayed_categories = [
            item['category_name']
            for swiper in response.context['product_swipers']
            for item in swiper['products']
        ]
        self.assertEqual(displayed_categories, expected_categories)

    def test_sales_page_splits_catalog_into_two_product_slides(self):
        response = self.client.get(reverse('shop:sales_home'))

        swipers = response.context['product_swipers']
        available_products = Product.objects.filter(is_available=True).count()
        self.assertEqual(len(swipers), 2)
        self.assertEqual(
            sum(len(swiper['products']) for swiper in swipers),
            available_products,
        )
        self.assertEqual([swiper['initial_position'] for swiper in swipers], [1, 1])
        self.assertTrue(
            all(
                len(slide) <= 2
                for swiper in swipers
                for slide in swiper['slides'][1:-1]
            )
        )
        self.assertEqual(
            response.content.decode().count('data-catalog-slide'),
            sum(swiper['slide_count'] + 2 for swiper in swipers),
        )

    def test_product_detail_displays_add_to_cart_form(self):
        response = self.client.get(
            reverse('shop:product_detail', args=(self.product.pk,))
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Savatga qo‘shish')
        self.assertContains(response, 'class="product-visual"')
        self.assertContains(response, 'class="detail-order-price"')
        self.assertContains(response, 'Ismingiz')
        self.assertContains(response, 'Telefon raqamingiz')
        self.assertContains(response, 'Yetkazib berish usuli')
        self.assertContains(response, 'Yetkazib berish manzili')
        self.assertContains(response, 'value="1"')
        self.assertContains(response, '<strong id="order-total">2500 so‘m</strong>')

    def test_confirmed_order_updates_stock_and_sold_count(self):
        add_response = self.add_to_cart(quantity='2')
        self.assertRedirects(add_response, reverse('shop:sales_home'))
        cart_page = self.client.get(reverse('shop:cart'))
        self.assertContains(cart_page, '2 dona')
        self.assertContains(cart_page, 'value="Ali Valiyev"')
        self.assertContains(cart_page, 'value="+998901234567"')
        self.assertContains(cart_page, 'value="pickup"')
        self.assertEqual(SaleOrder.objects.count(), 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, Decimal('10'))

        response = self.client.post(
            reverse('shop:cart'),
            self.checkout_data(
                SaleOrder.DeliveryMethod.COURIER,
                'Toshkent, Chilonzor',
            ),
            follow=True,
        )
        order = SaleOrder.objects.get()
        self.assertRedirects(
            response,
            reverse('shop:order_success', args=(order.pk,)),
        )
        self.assertContains(response, 'Sut')
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, Decimal('8'))
        self.assertEqual(self.product.sold_count, Decimal('2'))
        self.assertEqual(order.total_price, Decimal('5000'))
        self.assertEqual(order.delivery_address, 'Toshkent, Chilonzor')
        self.assertEqual(order.customer, self.user)
        order_details = self.client.get(
            reverse('shop:order_success', args=(order.pk,))
        )
        self.assertContains(order_details, 'Telefon raqami')
        self.assertContains(order_details, '+998901234567')
        self.assertContains(order_details, 'Yetkazish joyi')
        self.assertContains(order_details, 'Toshkent, Chilonzor')
        self.assertNotContains(order_details, 'Ali Valiyev')
        self.assertNotContains(order_details, 'Jami')
        self.assertNotContains(order_details, 'Buyurtmangiz qabul qilindi!')
        self.assertContains(order_details, '<span class="counter-order-count">1</span>')
        detail_content = order_details.content.decode()
        self.assertLess(
            detail_content.index('class="counter-order-count">1</span>'),
            detail_content.index('class="confirmation-icon"'),
        )

        homepage = self.client.get(reverse('shop:sales_home'))
        self.assertContains(homepage, '<strong>2</strong>')
        self.assertContains(homepage, '<span>dona</span>')
        self.assertContains(homepage, 'Oxirgi buyurtma miqdori')
        self.assertContains(homepage, 'Sotib olindi')
        self.assertContains(homepage, '<span class="counter-order-count">1</span>')
        self.assertContains(homepage, 'Sut buyurtmasi tafsilotlari')

    def test_checkout_keeps_each_product_on_a_separate_receipt_line(self):
        onion = Product.objects.create(
            name='Piyoz',
            category=Product.Category.FRUIT_VEGETABLE,
            description='Yangi piyoz.',
            price=Decimal('3000'),
            unit='kg',
            stock=Decimal('10'),
        )
        potato = Product.objects.create(
            name='Kartoshka',
            category=Product.Category.FRUIT_VEGETABLE,
            description='Yangi kartoshka.',
            price=Decimal('6500'),
            unit='kg',
            stock=Decimal('10'),
        )
        self.add_to_cart(onion, '2')
        self.add_to_cart(potato, '3')
        self.add_to_cart(onion, '1')

        cart_page = self.client.get(reverse('shop:cart'))
        self.assertContains(cart_page, 'Piyoz')
        self.assertContains(cart_page, 'Kartoshka')
        self.assertEqual(cart_page.content.decode().count('3 kg'), 2)

        response = self.client.post(
            reverse('shop:cart'),
            self.checkout_data(),
            follow=True,
        )

        orders = list(SaleOrder.objects.order_by('product__name'))
        self.assertEqual(len(orders), 2)
        self.assertEqual(orders[0].product, potato)
        self.assertEqual(orders[0].quantity, Decimal('3'))
        self.assertEqual(orders[1].product, onion)
        self.assertEqual(orders[1].quantity, Decimal('3'))
        self.assertEqual(orders[0].checkout_id, orders[1].checkout_id)
        self.assertContains(response, 'Piyoz')
        self.assertContains(response, 'Kartoshka')
        receipt_content = response.content.decode()
        self.assertEqual(receipt_content.count('class="confirmation-card"'), 6)
        self.assertEqual(receipt_content.count('<dt>Mahsulot</dt>'), 6)
        self.assertEqual(receipt_content.count('<dd>Piyoz</dd>'), 3)
        self.assertEqual(receipt_content.count('<dd>Kartoshka</dd>'), 3)
        onion.refresh_from_db()
        potato.refresh_from_db()
        self.assertEqual(onion.stock, Decimal('7'))
        self.assertEqual(onion.sold_count, Decimal('3'))
        self.assertEqual(potato.stock, Decimal('7'))
        self.assertEqual(potato.sold_count, Decimal('3'))
        self.assertNotContains(self.client.get(reverse('shop:cart')), 'Savat jami')

    def test_confirmed_items_appear_in_the_admin_swiper(self):
        potato = Product.objects.create(
            name='Kartoshka',
            category=Product.Category.FRUIT_VEGETABLE,
            description='Yangi kartoshka.',
            price=Decimal('6500'),
            unit='kg',
            stock=Decimal('10'),
        )
        self.add_to_cart(quantity='2')
        self.add_to_cart(potato, quantity='3')
        self.client.post(
            reverse('shop:cart'),
            self.checkout_data(),
        )
        self.assertEqual(SaleOrder.objects.count(), 2)

        admin_user = get_user_model().objects.create_superuser(
            username='swiper-admin',
            password='M0ch@1234Long',
        )
        self.client.force_login(admin_user)
        response = self.client.get(reverse('shop:admin_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sut')
        self.assertContains(response, 'Kartoshka')
        self.assertEqual(response.content.decode().count('class="order-card"'), 5)
        rendered_orders = response.content.decode()
        self.assertEqual(rendered_orders.count('<dd>1 dona</dd>'), 2)
        self.assertEqual(rendered_orders.count('<dd>1 kg</dd>'), 3)
        self.assertContains(response, '5 ta buyurtma birligi')
        self.assertContains(response, 'Yangilash')

    def test_staff_checkout_redirects_to_admin_panel(self):
        admin_user = get_user_model().objects.create_superuser(
            username='checkout-admin',
            password='M0ch@1234Long',
        )
        self.client.force_login(admin_user)

        self.add_to_cart(quantity='2')
        response = self.client.post(
            reverse('shop:cart'),
            self.checkout_data(),
        )

        self.assertRedirects(response, reverse('shop:admin_dashboard'))

    def test_checkout_does_not_partially_decrement_stock_if_one_item_is_unavailable(self):
        onion = Product.objects.create(
            name='Piyoz',
            category=Product.Category.FRUIT_VEGETABLE,
            description='Yangi piyoz.',
            price=Decimal('3000'),
            unit='kg',
            stock=Decimal('10'),
        )
        potato = Product.objects.create(
            name='ZKartoshka',
            category=Product.Category.FRUIT_VEGETABLE,
            description='Yangi kartoshka.',
            price=Decimal('6500'),
            unit='kg',
            stock=Decimal('10'),
        )
        self.add_to_cart(onion, '2')
        self.add_to_cart(potato, '3')
        potato.stock = Decimal('1')
        potato.save(update_fields=('stock',))

        response = self.client.post(
            reverse('shop:cart'),
            self.checkout_data(),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ZKartoshka: omborda savatdagi miqdor qolmagan.')
        self.assertEqual(SaleOrder.objects.count(), 0)
        onion.refresh_from_db()
        potato.refresh_from_db()
        self.assertEqual(onion.stock, Decimal('10'))
        self.assertEqual(potato.stock, Decimal('1'))

    def test_confirmation_shows_each_unit_as_a_separate_receipt(self):
        order_ids = []
        for quantity in ('1', '2', '3'):
            self.add_to_cart(quantity=quantity)
            response = self.client.post(
                reverse('shop:cart'),
                self.checkout_data(),
            )
            order = SaleOrder.objects.latest('pk')
            self.assertEqual(
                response.url,
                reverse('shop:order_success', args=(order.pk,)),
            )
            order_ids.append(order.pk)

        receipt_history = self.client.get(
            reverse('shop:order_success', args=(order_ids[-1],))
        )

        self.assertEqual(
            receipt_history.content.decode().count('class="confirmation-card"'),
            3,
        )
        self.assertEqual(
            receipt_history.content.decode().count('<dt>Mahsulot</dt>'),
            3,
        )
        self.assertEqual(receipt_history.content.decode().count('1 dona'), 3)
        self.assertNotContains(receipt_history, '3 dona')
        self.assertNotContains(receipt_history, '2 dona')
        self.assertContains(receipt_history, '<span class="counter-order-count">1</span>')
        self.assertContains(receipt_history, '<span class="counter-order-count">2</span>')
        self.assertContains(receipt_history, '<span class="counter-order-count">3</span>')

    def test_customer_order_count_appears_before_receipt_icon(self):
        for _ in range(2):
            SaleOrder.objects.create(
                product=self.product,
                customer=self.user,
                customer_name='Ali Valiyev',
                phone='+998901234567',
                quantity=Decimal('1'),
                unit_price=self.product.price,
                delivery_method=SaleOrder.DeliveryMethod.PICKUP,
            )
        other_customer = get_user_model().objects.create_user(
            username='another-order-customer',
            password='M0ch@1234Long',
        )
        SaleOrder.objects.create(
            product=self.product,
            customer=other_customer,
            customer_name='Other Customer',
            phone='+998901234568',
            quantity=Decimal('1'),
            unit_price=self.product.price,
            delivery_method=SaleOrder.DeliveryMethod.PICKUP,
        )

        response = self.client.get(reverse('shop:sales_home'))

        self.assertContains(response, '<span class="counter-order-count">2</span>')
        content = response.content.decode()
        self.assertLess(
            content.index('class="counter-order-count">2</span>'),
            content.index('class="counter-icon"'),
        )

    def test_order_details_are_only_available_to_the_customer(self):
        order = SaleOrder.objects.create(
            product=self.product,
            customer=self.user,
            customer_name='Ali Valiyev',
            phone='+998901234567',
            quantity=Decimal('1'),
            unit_price=self.product.price,
            delivery_method=SaleOrder.DeliveryMethod.PICKUP,
        )
        other_customer = get_user_model().objects.create_user(
            username='order-details-customer',
            password='M0ch@1234Long',
        )
        self.client.force_login(other_customer)

        response = self.client.get(
            reverse('shop:order_success', args=(order.pk,))
        )

        self.assertEqual(response.status_code, 404)

    def test_order_status_is_not_shown_to_another_customer(self):
        other_customer = get_user_model().objects.create_user(
            username='another-customer',
            password='M0ch@1234Long',
        )
        SaleOrder.objects.create(
            product=self.product,
            customer=other_customer,
            customer_name='Other Customer',
            phone='+998901234568',
            quantity=Decimal('1'),
            unit_price=self.product.price,
            delivery_method=SaleOrder.DeliveryMethod.PICKUP,
        )

        homepage = self.client.get(reverse('shop:sales_home'))

        self.assertNotContains(homepage, 'Sotib olindi')
        self.assertNotContains(homepage, 'Oxirgi buyurtma: Sut')

    def test_single_confirmed_order_returns_home_and_shows_one_sold(self):
        self.add_to_cart()
        response = self.client.post(
            reverse('shop:cart'),
            self.checkout_data(),
            follow=True,
        )

        self.assertRedirects(
            response,
            reverse('shop:order_success', args=(SaleOrder.objects.get().pk,)),
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.sold_count, Decimal('1'))
        homepage = self.client.get(reverse('shop:sales_home'))
        self.assertContains(homepage, 'Sotilgan: 1 dona')
        order = SaleOrder.objects.get()
        order_details = self.client.get(
            reverse('shop:order_success', args=(order.pk,))
        )
        self.assertContains(order_details, '1 dona')
        self.assertContains(order_details, 'Do‘kondan olib kelish')
        self.assertContains(order_details, '+998901234567')

    def test_pickup_order_does_not_require_address(self):
        self.add_to_cart()
        response = self.client.post(
            reverse('shop:cart'),
            self.checkout_data(),
        )

        self.assertRedirects(
            response,
            reverse('shop:order_success', args=(SaleOrder.objects.get().pk,)),
        )
        self.assertEqual(SaleOrder.objects.get().delivery_address, '')

    def test_fractional_quantity_is_supported_for_weighted_goods(self):
        self.product.unit = 'kg'
        self.product.save(update_fields=('unit',))

        self.add_to_cart(quantity='0.5')
        response = self.client.post(
            reverse('shop:cart'),
            self.checkout_data(),
        )

        self.assertRedirects(
            response,
            reverse('shop:order_success', args=(SaleOrder.objects.get().pk,)),
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, Decimal('9.5'))
        self.assertEqual(self.product.sold_count, Decimal('0.5'))
        self.assertEqual(SaleOrder.objects.get().total_price, Decimal('1250'))

    def test_courier_order_requires_an_address(self):
        self.add_to_cart()
        response = self.client.post(
            reverse('shop:cart'),
            self.checkout_data(SaleOrder.DeliveryMethod.COURIER),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(SaleOrder.objects.count(), 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, Decimal('10'))

    def test_order_cannot_exceed_stock(self):
        response = self.add_to_cart(quantity='11')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(SaleOrder.objects.count(), 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, Decimal('10'))

# Create your tests here.
