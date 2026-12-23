from decimal import Decimal

from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Product, SaleOrder


class ProductSerializer(serializers.ModelSerializer):
    category_label = serializers.CharField(source='get_category_display', read_only=True)

    class Meta:
        model = Product
        fields = (
            'id',
            'name',
            'category',
            'category_label',
            'description',
            'price',
            'unit',
            'stock',
            'sold_count',
            'emoji',
            'is_available',
        )


class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = get_user_model()
        fields = ('username', 'first_name', 'email', 'password')

    def create(self, validated_data):
        user_model = get_user_model()
        user = user_model(**validated_data)
        try:
            password_validation.validate_password(validated_data['password'], user)
        except DjangoValidationError as error:
            raise serializers.ValidationError({'password': error.messages}) from error
        user.set_password(validated_data['password'])
        user.save()
        return user


class CartQuantitySerializer(serializers.Serializer):
    quantity = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0.01'),
    )


class CartAddSerializer(CartQuantitySerializer):
    product_id = serializers.IntegerField(min_value=1)


class CheckoutSerializer(serializers.Serializer):
    customer_name = serializers.CharField(max_length=120)
    phone = serializers.CharField(max_length=30)
    delivery_method = serializers.ChoiceField(choices=SaleOrder.DeliveryMethod.choices)
    delivery_address = serializers.CharField(max_length=255, required=False, allow_blank=True)

    def validate(self, attrs):
        attrs['delivery_address'] = attrs.get('delivery_address', '').strip()
        if (
            attrs['delivery_method'] == SaleOrder.DeliveryMethod.COURIER
            and not attrs['delivery_address']
        ):
            raise serializers.ValidationError(
                {'delivery_address': 'Kuryer uchun manzilni kiriting.'}
            )
        return attrs


class OrderSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    total_price = serializers.DecimalField(
        max_digits=20,
        decimal_places=2,
        read_only=True,
    )
    delivery_method_label = serializers.CharField(
        source='get_delivery_method_display',
        read_only=True,
    )

    class Meta:
        model = SaleOrder
        fields = (
            'id',
            'product',
            'customer_name',
            'phone',
            'quantity',
            'unit_price',
            'total_price',
            'delivery_method',
            'delivery_method_label',
            'delivery_address',
            'created_at',
            'checkout_id',
        )
