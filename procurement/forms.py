from django import forms
from .models import GoodsReceipt, Supplier
from inventory.models import InventoryItem

class GoodsReceiptForm(forms.ModelForm):
    class Meta:
        model = GoodsReceipt
        fields = ['supplier', 'item', 'quantity', 'unit_cost', 'date_received', 'notes']
        widgets = {
            'date_received': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['supplier'].queryset = Supplier.objects.filter(is_active=True)
        self.fields['item'].queryset = InventoryItem.objects.filter(
            item_type__in=['raw_material', 'packaging_material'],
            is_active=True
        )


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ['name', 'supplier_type', 'phone', 'momo_provider', 'location', 'is_active']