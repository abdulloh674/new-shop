import uuid
from decimal import Decimal, InvalidOperation

from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.db.models import F, Q
from django.utils.decorators import method_decorator
from rest_framework.permissions import BasePermission
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .api_serializers import (
    CartAddSerializer,
    CartQuantitySerializer,
    CheckoutSerializer,
    OrderSerializer,
    ProductSerializer,
    RegistrationSerializer,
)
from .models import Product, SaleOrder
from .views import OutOfStockError


CART_SESSION_KEY = 'shopping_cart'


class CanViewSaleOrders(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.has_perm('shop.view_saleorder')


def _quantity_for_product(product, quantity):
    if quantity > product.stock:
        raise ValidationError({'quantity': 'Omborda buncha mahsulot qolmagan.'})
    if product.unit == 'dona' and quantity != quantity.to_integral_value():
        raise ValidationError(
            {'quantity': 'Dona bilan sotiladigan mahsulot butun son bo‘lishi kerak.'}
        )


def _cart_items(request):
    raw_cart = request.session.get(CART_SESSION_KEY, {})
    product_ids = []
    quantities = {}
    for product_id, raw_quantity in raw_cart.items():
        try:
            normalized_id = int(product_id)
            quantity = Decimal(str(raw_quantity))
        except (TypeError, ValueError, InvalidOperation):
            continue
        if normalized_id > 0 and quantity > 0:
            product_ids.append(normalized_id)
            quantities[normalized_id] = quantity

    products = Product.objects.filter(pk__in=product_ids).order_by('name')
    return [
        {
            'product': product,
            'quantity': quantities[product.pk],
            'line_total': quantities[product.pk] * product.price,
            'available': product.is_available and quantities[product.pk] <= product.stock,
        }
        for product in products
    ]


def _serialize_cart(request):
    items = _cart_items(request)
    return {
        'items': [
            {
                'product': ProductSerializer(item['product']).data,
                'quantity': item['quantity'],
                'line_total': item['line_total'],
                'available': item['available'],
            }
            for item in items
        ],
        'total': sum((item['line_total'] for item in items), Decimal('0')),
    }


@method_decorator(ensure_csrf_cookie, name='dispatch')
class CsrfView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({'detail': 'CSRF cookie set'})


class ProductListView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        products = Product.objects.filter(is_available=True)
        category = request.query_params.get('category')
        if category:
            products = products.filter(category=category)
        return Response(ProductSerializer(products, many=True).data)


@method_decorator(ensure_csrf_cookie, name='dispatch')
class RegisterView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        login(request, user)
        return Response(
            {
                'id': user.pk,
                'username': user.username,
                'first_name': user.first_name,
                'is_staff': user.is_staff and user.has_perm('shop.view_saleorder'),
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username', '')
        password = request.data.get('password', '')
        if not isinstance(username, str) or not isinstance(password, str):
            raise ValidationError({'detail': 'Login yoki parol noto‘g‘ri.'})
        user = authenticate(request, username=username, password=password)
        if user is None:
            raise ValidationError({'detail': 'Login yoki parol noto‘g‘ri.'})
        login(request, user)
        return Response(
            {
                'id': user.pk,
                'username': user.username,
                'first_name': user.first_name,
                'is_staff': user.is_staff and user.has_perm('shop.view_saleorder'),
            }
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response(
            {
                'id': user.pk,
                'username': user.username,
                'first_name': user.first_name,
                'is_staff': user.is_staff and user.has_perm('shop.view_saleorder'),
            }
        )


class CartView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(_serialize_cart(request))

    def post(self, request):
        serializer = CartAddSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = Product.objects.filter(
            pk=serializer.validated_data['product_id'],
            is_available=True,
        ).first()
        if product is None:
            raise ValidationError({'product_id': 'Mahsulot topilmadi yoki sotuvda yo‘q.'})

        cart = request.session.get(CART_SESSION_KEY, {})
        try:
            existing_quantity = Decimal(str(cart.get(str(product.pk), '0')))
        except (TypeError, InvalidOperation):
            existing_quantity = Decimal('0')
        quantity = existing_quantity + serializer.validated_data['quantity']
        _quantity_for_product(product, quantity)
        cart[str(product.pk)] = str(quantity)
        request.session[CART_SESSION_KEY] = cart
        return Response(_serialize_cart(request), status=status.HTTP_200_OK)


class CartItemView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, product_id):
        serializer = CartQuantitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = Product.objects.filter(pk=product_id, is_available=True).first()
        if product is None:
            raise ValidationError({'product_id': 'Mahsulot topilmadi yoki sotuvda yo‘q.'})
        quantity = serializer.validated_data['quantity']
        _quantity_for_product(product, quantity)
        cart = request.session.get(CART_SESSION_KEY, {})
        if str(product_id) not in cart:
            raise ValidationError({'product_id': 'Mahsulot savatda yo‘q.'})
        cart[str(product_id)] = str(quantity)
        request.session[CART_SESSION_KEY] = cart
        return Response(_serialize_cart(request))

    def delete(self, request, product_id):
        cart = request.session.get(CART_SESSION_KEY, {})
        cart.pop(str(product_id), None)
        request.session[CART_SESSION_KEY] = cart
        return Response(_serialize_cart(request))


class CheckoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        items = _cart_items(request)
        cart_ids = set(request.session.get(CART_SESSION_KEY, {}))
        present_ids = {str(item['product'].pk) for item in items}
        if not items or cart_ids - present_ids:
            raise ValidationError({'detail': 'Savat bo‘sh yoki undagi mahsulot mavjud emas.'})
        for item in items:
            if not item['available']:
                raise ValidationError(
                    {'detail': f"{item['product'].name}: mahsulot mavjud emas yoki yetarli emas."}
                )

        checkout_id = uuid.uuid4()
        orders = []
        try:
            with transaction.atomic():
                for item in items:
                    product = item['product']
                    quantity = item['quantity']
                    updated = Product.objects.filter(
                        pk=product.pk,
                        stock__gte=quantity,
                        is_available=True,
                    ).update(
                        stock=F('stock') - quantity,
                        sold_count=F('sold_count') + quantity,
                    )
                    if not updated:
                        raise OutOfStockError(product.name)

                    orders.append(
                        SaleOrder.objects.create(
                            product=product,
                            customer=request.user,
                            customer_name=serializer.validated_data['customer_name'],
                            phone=serializer.validated_data['phone'],
                            quantity=quantity,
                            unit_price=product.price,
                            delivery_method=serializer.validated_data['delivery_method'],
                            delivery_address=serializer.validated_data['delivery_address'],
                            checkout_id=checkout_id,
                        )
                    )
        except OutOfStockError as error:
            raise ValidationError(
                {'detail': f'{error.product_name}: omborda savatdagi miqdor qolmagan.'}
            ) from error

        request.session.pop(CART_SESSION_KEY, None)
        return Response(
            OrderSerializer(orders, many=True).data,
            status=status.HTTP_201_CREATED,
        )


class OrderListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = SaleOrder.objects.filter(customer=request.user).select_related('product')
        return Response(OrderSerializer(orders, many=True).data)


class AdminOrderListView(APIView):
    permission_classes = [CanViewSaleOrders]

    def get(self, request):
        orders = SaleOrder.objects.select_related('product', 'customer')
        query = request.query_params.get('q', '').strip()
        delivery = request.query_params.get('delivery', '')
        if query:
            orders = orders.filter(
                Q(customer_name__icontains=query)
                | Q(phone__icontains=query)
                | Q(product__name__icontains=query)
            )
        if delivery in dict(SaleOrder.DeliveryMethod.choices):
            orders = orders.filter(delivery_method=delivery)
        return Response(OrderSerializer(orders[:100], many=True).data)
