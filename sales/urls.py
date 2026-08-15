from django.urls import path
from . import views

urlpatterns = [
    path('orders/', views.sales_order_list, name='sales_order_list'),
    path('orders/new/', views.sales_order_create, name='sales_order_create'),
    path('orders/<int:pk>/', views.sales_order_detail, name='sales_order_detail'),
    path('orders/<int:pk>/dispatch/', views.sales_order_dispatch, name='sales_order_dispatch'),
    path('orders/<int:pk>/invoice/', views.sales_order_invoice, name='sales_order_invoice'),
    path('orders/<int:pk>/invoice/pdf/', views.sales_order_invoice_pdf, name='sales_order_invoice_pdf'),
    path('customers/', views.customer_list, name='customer_list'),
    path('customers/new/', views.customer_create, name='customer_create'),
    path('customers/<int:pk>/edit/', views.customer_edit, name='customer_edit'),
    path('customers/<int:pk>/toggle/', views.customer_toggle_active, name='customer_toggle_active'),
]