from django.contrib import admin
from .models import InventoryItem, InventoryTransaction

@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'sku', 'item_type', 'current_stock', 'unit_of_measure', 'reorder_level', 'is_low_stock')
    list_filter = ('item_type', 'is_active')
    search_fields = ('name', 'sku')

@admin.register(InventoryTransaction)
class InventoryTransactionAdmin(admin.ModelAdmin):
    list_display = ('item', 'transaction_type', 'quantity', 'reference_type', 'performed_by', 'timestamp')
    list_filter = ('transaction_type', 'reference_type')
    search_fields = ('item__name',)