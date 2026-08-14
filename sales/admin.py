from django.contrib import admin
from .models import Customer, SalesOrder, SalesOrderItem
from .services import process_dispatch

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'customer_type', 'phone', 'location', 'is_active')
    list_filter = ('customer_type', 'is_active')
    search_fields = ('name', 'phone')

class SalesOrderItemInline(admin.TabularInline):
    model = SalesOrderItem
    extra = 3

@admin.register(SalesOrder)
class SalesOrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'customer', 'order_date', 'status', 'payment_status', 'display_total', 'display_balance')
    list_filter = ('status', 'payment_status', 'order_date')
    search_fields = ('order_number', 'customer__name')
    readonly_fields = ('order_number', 'payment_status', 'amount_paid')
    inlines = [SalesOrderItemInline]

    def display_total(self, obj):
        return obj.total_amount
    display_total.short_description = 'Total Amount'

    def display_balance(self, obj):
        return obj.balance_due
    display_balance.short_description = 'Balance Due'

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        process_dispatch(form.instance)