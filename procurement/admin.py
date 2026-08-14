from django.contrib import admin
from .models import Supplier, SupplierItem, GoodsReceipt

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('name', 'supplier_type', 'phone', 'momo_provider', 'is_active')
    list_filter = ('supplier_type', 'is_active')
    search_fields = ('name', 'phone')

@admin.register(SupplierItem)
class SupplierItemAdmin(admin.ModelAdmin):
    list_display = ('supplier', 'item', 'unit_price')
    search_fields = ('supplier__name', 'item__name')

@admin.register(GoodsReceipt)
class GoodsReceiptAdmin(admin.ModelAdmin):
    list_display = ('receipt_number', 'supplier', 'item', 'quantity', 'total_cost', 'quality_status', 'payment_status', 'date_received')
    list_filter = ('quality_status', 'payment_status', 'date_received')
    search_fields = ('receipt_number', 'supplier__name', 'item__name')
    readonly_fields = ('receipt_number', 'total_cost', 'quality_status', 'payment_status')