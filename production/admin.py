from django.contrib import admin
from .models import ProductionBatch, ProductionConsumption

class ProductionConsumptionInline(admin.TabularInline):
    model = ProductionConsumption
    extra = 3

@admin.register(ProductionBatch)
class ProductionBatchAdmin(admin.ModelAdmin):
    list_display = ('batch_number', 'finished_product', 'quantity_produced', 'status', 'date_produced', 'supervised_by')
    list_filter = ('status', 'date_produced')
    search_fields = ('batch_number', 'finished_product__name')
    readonly_fields = ('batch_number', 'status')
    inlines = [ProductionConsumptionInline]