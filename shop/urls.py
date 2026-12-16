from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import LoginForm

urlpatterns = [
    path('', views.index, name='home-page'),
    path('category/<slug:slug>/', views.category_products, name='category-page'),
    path('support/', views.view_support, name='support-page'),
    path('cart/', views.cart_detail, name='cart-page'),
    path('cart/add/<slug:slug>/', views.cart_add, name='cart-add'),
    path('cart/remove/<slug:slug>/', views.cart_remove, name='cart-remove'),
    path('cart/clear/', views.cart_clear, name='cart-clear'),
    path('cart/update/<slug:slug>/', views.cart_update, name='cart-update'),
    path('accounts/login/', auth_views.LoginView.as_view(
        template_name='shop/login.html', authentication_form=LoginForm, extra_context={'title': 'Log in'},
    ), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('accounts/signup/', views.signup, name='signup'),
    path('checkout/', views.checkout, name='checkout'),
    path('orders/', views.order_list, name='order-list'),
    path('orders/<int:pk>/', views.order_detail, name='order-detail'),
    path('orders/<int:pk>/pay/', views.order_pay, name='order-pay'),
    path('orders/<int:pk>/cancel/', views.order_cancel, name='order-cancel'),
    # Keep the catch-all slug route last so it never shadows the fixed routes above.
    path('<slug:slug>', views.view_products, name='product-details'),
]
