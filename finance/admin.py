from django.contrib import admin
from .models import SupplierPayment, CustomerPayment, Expense

@admin.register(SupplierPayment)
class SupplierPaymentAdmin(admin.ModelAdmin):
    list_display = ('payment_number', 'supplier', 'goods_receipt', 'amount', 'payment_method', 'payment_date')
    list_filter = ('payment_method', 'payment_date')
    search_fields = ('payment_number', 'supplier__name', 'reference_code')
    readonly_fields = ('payment_number',)

@admin.register(CustomerPayment)
class CustomerPaymentAdmin(admin.ModelAdmin):
    list_display = ('payment_number', 'customer', 'sales_order', 'amount', 'payment_method', 'payment_date')
    list_filter = ('payment_method', 'payment_date')
    search_fields = ('payment_number', 'customer__name', 'reference_code')
    readonly_fields = ('payment_number',)

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('expense_number', 'category', 'description', 'amount', 'expense_date', 'recorded_by')
    list_filter = ('category', 'expense_date')
    search_fields = ('expense_number', 'description')
    readonly_fields = ('expense_number',)