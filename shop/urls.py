from django.contrib.auth import views as auth_views
from django.urls import path

from .forms import StoreAuthenticationForm
from . import views


app_name = 'shop'

urlpatterns = [
    path('home/', views.homega, name='home'),
    path('', views.sales_home, name='sales_home'),
    path('services/fast-delivery/', views.fast_delivery, name='fast_delivery'),
    path('services/couriers/<int:courier_id>/delete/', views.delete_courier, name='delete_courier'),
    path('services/quality-guarantee/', views.quality_guarantee, name='quality_guarantee'),
    path('services/support-24-7/', views.support_24_7, name='support_24_7'),
    path('admin-panel/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/order-updates/', views.admin_order_updates, name='admin_order_updates'),
    path('account/register/', views.register, name='register'),
    path(
        'account/login/',
        auth_views.LoginView.as_view(
            template_name='shop/login.html',
            authentication_form=StoreAuthenticationForm,
            redirect_authenticated_user=True,
        ),
        name='login',
    ),
    path('account/delete/', views.delete_account, name='delete_account'),
    path('cart/', views.cart, name='cart'),
    path('products/<int:product_id>/', views.product_detail, name='product_detail'),
    path('orders/<int:order_id>/', views.order_success, name='order_success'),
]
