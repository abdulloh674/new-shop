from django.urls import path

from . import api_views


app_name = 'shop_api'

urlpatterns = [
    path('csrf/', api_views.CsrfView.as_view(), name='csrf'),
    path('products/', api_views.ProductListView.as_view(), name='products'),
    path('auth/register/', api_views.RegisterView.as_view(), name='register'),
    path('auth/login/', api_views.LoginView.as_view(), name='login'),
    path('auth/logout/', api_views.LogoutView.as_view(), name='logout'),
    path('auth/me/', api_views.CurrentUserView.as_view(), name='current_user'),
    path('cart/', api_views.CartView.as_view(), name='cart'),
    path('cart/items/<int:product_id>/', api_views.CartItemView.as_view(), name='cart_item'),
    path('orders/', api_views.OrderListView.as_view(), name='orders'),
    path('orders/checkout/', api_views.CheckoutView.as_view(), name='checkout'),
    path('admin/orders/', api_views.AdminOrderListView.as_view(), name='admin_orders'),
]
