from django.urls import path
from . import views

urlpatterns = [
    path('goods-receipts/', views.goods_receipt_list, name='goods_receipt_list'),
    path('goods-receipts/new/', views.goods_receipt_create, name='goods_receipt_create'),
    path('goods-receipts/<int:pk>/', views.goods_receipt_detail, name='goods_receipt_detail'),
    path('suppliers/', views.supplier_list, name='supplier_list'),
    path('suppliers/new/', views.supplier_create, name='supplier_create'),
    path('suppliers/<int:pk>/edit/', views.supplier_edit, name='supplier_edit'),
    path('suppliers/<int:pk>/toggle/', views.supplier_toggle_active, name='supplier_toggle_active'),
]