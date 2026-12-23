import uuid
from decimal import Decimal

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import AccountCreationForm, AddToCartForm, CartItemForm, CheckoutForm, CourierForm
from .models import Courier, Product, SaleOrder


CART_SESSION_KEY = 'shopping_cart'
CHECKOUT_SESSION_KEY = 'checkout_details'


class OutOfStockError(Exception):
    def __init__(self, product_name):
        self.product_name = product_name

def homega(request):
    return render(request, 'shop/homega.html')

def _customer_order_groups(customer):
    orders = (
        SaleOrder.objects.filter(customer=customer)
        .select_related('product')
        .order_by('-created_at', '-pk')
    )
    order_groups = []
    groups_by_id = {}
    for order in orders:
        group_id = (
            ('checkout', order.checkout_id)
            if order.checkout_id
            else ('standalone', order.pk)
        )
        if group_id not in groups_by_id:
            group = {'order': order, 'items': []}
            groups_by_id[group_id] = group
            order_groups.append(group)
        groups_by_id[group_id]['items'].append(order)

    for group in order_groups:
        group['items'].sort(key=lambda item: item.product.name)
    return order_groups


def _expand_receipt_lines(order_lines):
    receipt_lines = []
    for order_line in order_lines:
        remaining_quantity = order_line.quantity
        while remaining_quantity > 0:
            line_quantity = min(Decimal('1'), remaining_quantity)
            receipt_lines.append(
                {
                    'order': order_line,
                    'product': order_line.product,
                    'quantity': line_quantity,
                    'unit_price': order_line.unit_price,
                }
            )
            remaining_quantity -= line_quantity
    return receipt_lines


def _get_cart_items(request):
    cart = request.session.get(CART_SESSION_KEY, {})
    product_ids = [int(product_id) for product_id in cart]
    products = Product.objects.filter(pk__in=product_ids).order_by('name')
    items = [
        {
            'product': product,
            'quantity': Decimal(cart[str(product.pk)]),
            'line_total': Decimal(cart[str(product.pk)]) * product.price,
        }
        for product in products
    ]
    missing_product_ids = sorted(set(product_ids) - {item['product'].pk for item in items})
    return items, missing_product_ids


def _render_cart(request, checkout_form=None, item_form=None, item_form_id=None):
    cart_items, missing_product_ids = _get_cart_items(request)
    for item in cart_items:
        if item['product'].pk == item_form_id:
            item['form'] = item_form
        else:
            item['form'] = CartItemForm(
                product=item['product'],
                initial={'quantity': item['quantity']},
            )
    return render(
        request,
        'shop/cart.html',
        {
            'cart_items': cart_items,
            'missing_product_ids': missing_product_ids,
            'cart_total': sum(
                (item['line_total'] for item in cart_items),
                Decimal('0'),
            ),
            'checkout_form': checkout_form or CheckoutForm(
                initial=request.session.get(CHECKOUT_SESSION_KEY, {}),
            ),
        },
    )


@login_required
def fast_delivery(request):
    courier_id = request.GET.get('edit')
    edit_courier = None
    if courier_id:
        edit_courier = get_object_or_404(Courier, pk=courier_id)

    if request.method == 'POST':
        form = CourierForm(request.POST, instance=edit_courier)
        if form.is_valid():
            courier = form.save()
            messages.success(
                request,
                f'{courier.full_name} ma\'lumotlari saqlandi.',
            )
            return redirect('shop:fast_delivery')
    else:
        form = CourierForm(instance=edit_courier)

    query = request.GET.get('q', '').strip()
    couriers = Courier.objects.all()
    if query:
        couriers = couriers.filter(
            Q(full_name__icontains=query)
            | Q(phone__icontains=query)
            | Q(address__icontains=query)
        )

    return render(
        request,
        'shop/fast_delivery.html',
        {
            'form': form,
            'edit_courier': edit_courier,
            'couriers': couriers,
            'query': query,
            'total_count': Courier.objects.count(),
            'active_count': Courier.objects.filter(status=Courier.Status.ACTIVE).count(),
            'delivering_count': Courier.objects.filter(status=Courier.Status.DELIVERING).count(),
        },
    )


@login_required
def delete_courier(request, courier_id):
    if request.method != 'POST':
        return redirect('shop:fast_delivery')
    courier = get_object_or_404(Courier, pk=courier_id)
    courier_name = courier.full_name
    courier.delete()
    messages.success(request, f'{courier_name} o‘chirildi.')
    return redirect('shop:fast_delivery')


def quality_guarantee(request):
    return render(request, 'shop/quality_guarantee.html')


def support_24_7(request):
    return render(request, 'shop/support_24_7.html')


@login_required
def sales_home(request):
    products = list(Product.objects.filter(is_available=True))
    category_choices = dict(Product.Category.choices)
    selected_category = request.GET.get('category', '')
    if selected_category not in category_choices:
        selected_category = ''
    if selected_category:
        products = [
            product for product in products
            if product.category == selected_category
        ]
    show_all_products = bool(selected_category) or request.GET.get('all') == '1'

    search_query = request.GET.get('q', '').strip()
    if search_query:
        products = [
            product for product in products
            if search_query.lower() in product.name.lower()
            or search_query.lower() in product.description.lower()
        ]
    featured_products = sorted(
        products,
        key=lambda product: (-product.sold_count, product.name),
    )
    if not show_all_products:
        featured_products = featured_products[:4]

    products_by_category = {}
    for product in products:
        products_by_category.setdefault(product.category, []).append(product)

    product_categories = [
        {'name': label, 'products': products_by_category.get(value, [])}
        for value, label in Product.Category.choices
        if products_by_category.get(value)
    ]
    catalog_products = [
        {'product': product, 'category_name': category['name']}
        for category in product_categories
        for product in category['products']
    ]
    midpoint = (len(catalog_products) + 1) // 2
    product_groups = [
        catalog_products[:midpoint],
        catalog_products[midpoint:],
    ]
    product_swipers = []
    for index, products_in_swiper in enumerate(product_groups):
        slides = [
            products_in_swiper[position:position + 2]
            for position in range(0, len(products_in_swiper), 2)
        ]
        if slides:
            product_swipers.append(
                {
                    'products': products_in_swiper,
                    'slides': [slides[-1], *slides, slides[0]],
                    'slide_count': len(slides),
                    'initial_position': 1,
                }
            )
    order_groups = _customer_order_groups(request.user)
    latest_order = order_groups[0]['order'] if order_groups else None
    daily_orders = list(
        SaleOrder.objects.filter(
            customer=request.user,
            created_at__date=timezone.localdate(),
        ).select_related('product')
    )
    daily_quantity = sum(
        (order.quantity for order in daily_orders),
        Decimal('0'),
    )
    daily_total = sum(
        (order.quantity * order.unit_price for order in daily_orders),
        Decimal('0'),
    )
    daily_products = list(
        Product.objects.filter(is_available=True)
        .order_by('-sold_count', 'name')[:3]
    )
    cart = request.session.get(CART_SESSION_KEY, {})
    cart_count = sum(1 for quantity in cart.values() if Decimal(quantity) > 0)
    return render(
        request,
        'shop/sales_home.html',
        {
            'product_categories': product_categories,
            'featured_products': featured_products,
            'product_swipers': product_swipers,
            'selected_category': selected_category,
            'selected_category_label': category_choices.get(selected_category, ''),
            'show_all_products': show_all_products,
            'daily_orders': daily_orders,
            'daily_quantity': daily_quantity,
            'daily_total': daily_total,
            'daily_products': daily_products,
            'order_count': len(order_groups),
            'latest_order': latest_order,
            'cart_count': cart_count,
            'search_query': search_query,
        },
    )


@staff_member_required
def admin_dashboard(request):
    if not request.user.has_perm('shop.view_saleorder'):
        raise PermissionDenied

    orders = SaleOrder.objects.select_related(
        'product',
        'customer',
    ).order_by('-created_at', '-pk')
    search_query = request.GET.get('q', '').strip()
    if search_query:
        orders = orders.filter(
            Q(customer_name__icontains=search_query)
            | Q(phone__icontains=search_query)
            | Q(product__name__icontains=search_query)
        )

    delivery_method = request.GET.get('delivery', '')
    delivery_methods = dict(SaleOrder.DeliveryMethod.choices)
    if delivery_method in delivery_methods:
        orders = orders.filter(delivery_method=delivery_method)
    else:
        delivery_method = ''

    order_cards = []
    for order in orders:
        order_lines = _expand_receipt_lines([order])
        for unit_index, line in enumerate(order_lines, start=1):
            order_cards.append(
                {
                    'order': order,
                    'product': line['product'],
                    'quantity': line['quantity'],
                    'unit_price': line['unit_price'],
                    'total_price': line['quantity'] * line['unit_price'],
                    'unit_index': unit_index,
                    'unit_count': len(order_lines),
                }
            )

    page_obj = Paginator(order_cards, 12).get_page(request.GET.get('page'))
    latest_order_id = (
        SaleOrder.objects.order_by('-pk').values_list('pk', flat=True).first() or 0
    )
    return render(
        request,
        'shop/admin_dashboard.html',
        {
            'page_obj': page_obj,
            'orders': page_obj.object_list,
            'latest_order_id': latest_order_id,
            'search_query': search_query,
            'selected_delivery_method': delivery_method,
            'delivery_methods': SaleOrder.DeliveryMethod.choices,
        },
    )


@staff_member_required
def admin_order_updates(request):
    if not request.user.has_perm('shop.view_saleorder'):
        raise PermissionDenied

    latest_order_id = (
        SaleOrder.objects.order_by('-pk').values_list('pk', flat=True).first() or 0
    )
    return JsonResponse({'latest_order_id': latest_order_id})


def register(request):
    if request.user.is_authenticated:
        return redirect('shop:sales_home')

    next_url = request.POST.get('next') or request.GET.get('next', '')
    form_data = request.POST if request.method == 'POST' else None
    form = AccountCreationForm(form_data)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('shop:sales_home')

    return render(
        request,
        'shop/register.html',
        {'form': form, 'next_url': next_url},
    )


@login_required
def delete_account(request):
    if request.method == 'POST':
        account = request.user
        logout(request)
        account.delete()
        return redirect('shop:register')

    return render(request, 'shop/delete_account.html')


@login_required
def product_detail(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_available=True)
    form_data = request.POST if request.method == 'POST' else None
    form = AddToCartForm(
        form_data,
        product=product,
        initial=request.session.get(CHECKOUT_SESSION_KEY, {}),
    )

    if request.method == 'POST' and form.is_valid():
        cart = request.session.get(CART_SESSION_KEY, {})
        quantity = form.cleaned_data['quantity']
        cart_quantity = Decimal(cart.get(str(product.pk), '0')) + quantity
        if cart_quantity > product.stock:
            form.add_error(
                'quantity',
                'Savatdagi mahsulot miqdori bilan birga ombordagidan oshib ketadi.',
            )
        else:
            cart[str(product.pk)] = str(cart_quantity)
            request.session[CART_SESSION_KEY] = cart
            request.session[CHECKOUT_SESSION_KEY] = {
                'customer_name': form.cleaned_data['customer_name'],
                'phone': form.cleaned_data['phone'],
                'delivery_method': form.cleaned_data['delivery_method'],
                'delivery_address': form.cleaned_data['delivery_address'],
            }
            messages.success(request, f'{product.name} savatga qo‘shildi.')
            return redirect('shop:sales_home')

    product.refresh_from_db()
    return render(
        request,
        'shop/product_detail.html',
        {'product': product, 'form': form},
    )


@login_required
def cart(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        product_id = request.POST.get('product_id')
        if action == 'remove':
            cart_contents = request.session.get(CART_SESSION_KEY, {})
            cart_contents.pop(product_id, None)
            request.session[CART_SESSION_KEY] = cart_contents
            return redirect('shop:cart')

        if action == 'update':
            product = get_object_or_404(Product, pk=product_id, is_available=True)
            item_form = CartItemForm(request.POST, product=product)
            if item_form.is_valid():
                request.session[CART_SESSION_KEY][str(product.pk)] = str(
                    item_form.cleaned_data['quantity']
                )
                request.session.modified = True
                return redirect('shop:cart')
            return _render_cart(
                request,
                item_form=item_form,
                item_form_id=product.pk,
            )

        if action == 'checkout':
            checkout_form = CheckoutForm(request.POST)
            cart_items, missing_product_ids = _get_cart_items(request)
            if not cart_items or missing_product_ids:
                checkout_form.add_error(
                    None,
                    'Savat bo‘sh yoki undagi mahsulotlardan biri endi mavjud emas.',
                )
            if checkout_form.is_valid() and cart_items and not missing_product_ids:
                checkout_id = uuid.uuid4()
                try:
                    with transaction.atomic():
                        for item in cart_items:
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

                        orders = [
                            SaleOrder.objects.create(
                                product=item['product'],
                                customer=request.user,
                                customer_name=checkout_form.cleaned_data['customer_name'],
                                phone=checkout_form.cleaned_data['phone'],
                                quantity=item['quantity'],
                                unit_price=item['product'].price,
                                delivery_method=checkout_form.cleaned_data['delivery_method'],
                                delivery_address=checkout_form.cleaned_data['delivery_address'],
                                checkout_id=checkout_id,
                            )
                            for item in cart_items
                        ]
                except OutOfStockError as error:
                    checkout_form.add_error(
                        None,
                        f'{error.product_name}: omborda savatdagi miqdor qolmagan.',
                    )
                else:
                    request.session.pop(CART_SESSION_KEY, None)
                    request.session.pop(CHECKOUT_SESSION_KEY, None)
                    if (
                        request.user.is_staff
                        and request.user.has_perm('shop.view_saleorder')
                    ):
                        return redirect('shop:admin_dashboard')
                    return redirect('shop:order_success', order_id=orders[-1].pk)
            return _render_cart(request, checkout_form=checkout_form)

        return redirect('shop:cart')

    return _render_cart(request)


@login_required
def order_success(request, order_id):
    order = get_object_or_404(
        SaleOrder.objects.select_related('product').filter(customer=request.user),
        pk=order_id,
    )
    if order.checkout_id:
        order_lines = list(
            SaleOrder.objects.filter(
                customer=request.user,
                checkout_id=order.checkout_id,
            ).select_related('product').order_by('product__name')
        )
    else:
        order_lines = [order]
    receipt_lines = _expand_receipt_lines(order_lines)
    return render(
        request,
        'shop/order_success.html',
        {
            'order_lines': receipt_lines,
        },
    )
