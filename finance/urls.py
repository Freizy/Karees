from django.urls import path
from . import views

urlpatterns = [
    path('payments/', views.payment_list, name='payment_list'),
    path('payments/supplier/new/', views.supplier_payment_create, name='supplier_payment_create'),
    path('payments/customer/new/', views.customer_payment_create, name='customer_payment_create'),
    path('payments/supplier/<int:pk>/', views.supplier_payment_detail, name='supplier_payment_detail'),
    path('payments/customer/<int:pk>/', views.customer_payment_detail, name='customer_payment_detail'),
    path('expenses/', views.expense_list, name='expense_list'),
    path('expenses/new/', views.expense_create, name='expense_create'),
]