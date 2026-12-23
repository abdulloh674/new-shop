from decimal import Decimal

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Courier, Product, SaleOrder


class CourierForm(forms.ModelForm):
    class Meta:
        model = Courier
        fields = (
            'full_name',
            'phone',
            'email',
            'address',
            'transport',
            'status',
            'photo_url',
        )
        widgets = {
            'full_name': forms.TextInput(attrs={'placeholder': 'Ism familiya'}),
            'phone': forms.TextInput(attrs={'placeholder': '+998 90 123 45 67'}),
            'email': forms.EmailInput(attrs={'placeholder': 'email@example.com'}),
            'address': forms.TextInput(attrs={'placeholder': 'Manzil'}),
            'transport': forms.TextInput(attrs={'placeholder': 'Masalan: Mototsikl'}),
            'status': forms.Select(),
            'photo_url': forms.URLInput(attrs={'placeholder': 'Rasm havolasi (ixtiyoriy)'}),
        }


class AccountCreationForm(UserCreationForm):
    username = forms.CharField(
        label='Foydalanuvchi nomi',
        max_length=150,
        widget=forms.TextInput(attrs={'autocomplete': 'username'}),
    )
    first_name = forms.CharField(label='Ismingiz', max_length=150)
    email = forms.EmailField(label='Elektron pochta', required=False)
    password1 = forms.CharField(
        label='Parol',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )
    password2 = forms.CharField(
        label='Parolni takrorlang',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = UserCreationForm.Meta.fields + ('first_name', 'email')


class StoreAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label='Foydalanuvchi nomi',
        widget=forms.TextInput(attrs={'autofocus': True, 'autocomplete': 'username'}),
    )
    password = forms.CharField(
        label='Parol',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}),
    )


class CartItemForm(forms.Form):
    quantity = forms.DecimalField(
        label='Miqdori',
        initial=Decimal('1'),
        min_value=Decimal('0.01'),
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'min': '0.01', 'step': '0.01'}),
    )

    def __init__(self, *args, product: Product, **kwargs):
        super().__init__(*args, **kwargs)
        self.product = product
        self.initial.setdefault('quantity', min(Decimal('1'), product.stock))
        self.fields['quantity'].widget.attrs['max'] = str(product.stock)
        if product.unit == 'dona':
            self.fields['quantity'].widget.attrs.update({'min': '1', 'step': '1'})

    def clean_quantity(self):
        quantity = self.cleaned_data['quantity']
        if quantity > self.product.stock:
            raise forms.ValidationError('Omborda buncha mahsulot qolmagan.')
        if (
            self.product.unit == 'dona'
            and quantity != quantity.to_integral_value()
        ):
            raise forms.ValidationError(
                'Dona bilan sotiladigan mahsulot butun son bo‘lishi kerak.'
            )
        return quantity


class CheckoutForm(forms.Form):
    customer_name = forms.CharField(
        label='Ismingiz',
        max_length=120,
        widget=forms.TextInput(attrs={'autocomplete': 'name'}),
    )
    phone = forms.CharField(
        label='Telefon raqamingiz',
        max_length=30,
        widget=forms.TelInput(attrs={'autocomplete': 'tel'}),
    )
    delivery_method = forms.ChoiceField(
        label='Yetkazib berish usuli',
        choices=SaleOrder.DeliveryMethod.choices,
        widget=forms.RadioSelect(attrs={'class': 'delivery-options'}),
    )
    delivery_address = forms.CharField(
        label='Yetkazib berish manzili',
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={'autocomplete': 'street-address'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial.setdefault(
            'delivery_method',
            SaleOrder.DeliveryMethod.PICKUP,
        )

    def clean(self):
        cleaned_data = super().clean()
        delivery_method = cleaned_data.get('delivery_method')
        address = cleaned_data.get('delivery_address', '').strip()

        if delivery_method == SaleOrder.DeliveryMethod.COURIER and not address:
            self.add_error('delivery_address', 'Kuryer uchun manzilni kiriting.')

        cleaned_data['delivery_address'] = address
        return cleaned_data


class AddToCartForm(CheckoutForm):
    quantity = forms.DecimalField(
        label='Miqdori',
        initial=Decimal('1'),
        min_value=Decimal('0.01'),
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'min': '0.01', 'step': '0.01'}),
    )

    def __init__(self, *args, product: Product, **kwargs):
        super().__init__(*args, **kwargs)
        self.product = product
        self.initial.setdefault('quantity', min(Decimal('1'), product.stock))
        self.fields['quantity'].widget.attrs['max'] = str(product.stock)
        if product.unit == 'dona':
            self.fields['quantity'].widget.attrs.update({'min': '1', 'step': '1'})
        self.order_fields(
            [
                'quantity',
                'customer_name',
                'phone',
                'delivery_method',
                'delivery_address',
            ]
        )

    def clean_quantity(self):
        quantity = self.cleaned_data['quantity']
        if quantity > self.product.stock:
            raise forms.ValidationError('Omborda buncha mahsulot qolmagan.')
        if (
            self.product.unit == 'dona'
            and quantity != quantity.to_integral_value()
        ):
            raise forms.ValidationError(
                'Dona bilan sotiladigan mahsulot butun son bo‘lishi kerak.'
            )
        return quantity
