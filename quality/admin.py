from django.contrib import admin
from .models import QualityCheck

@admin.register(QualityCheck)
class QualityCheckAdmin(admin.ModelAdmin):
    list_display = ('id', 'check_type', 'item', 'parameter', 'result', 'checked_by', 'date_checked')
    list_filter = ('check_type', 'result', 'date_checked')
    search_fields = ('item__name', 'parameter', 'notes')