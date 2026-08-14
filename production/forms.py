from django import forms
from django.forms import inlineformset_factory
from .models import ProductionBatch, ProductionConsumption
from inventory.models import InventoryItem

class ProductionBatchForm(forms.ModelForm):
    class Meta:
        model = ProductionBatch
        fields = ['finished_product', 'quantity_produced', 'date_produced', 'notes']
        widgets = {
            'date_produced': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['finished_product'].queryset = InventoryItem.objects.filter(
            item_type='finished_good', is_active=True
        )


class ProductionConsumptionForm(forms.ModelForm):
    class Meta:
        model = ProductionConsumption
        fields = ['item', 'quantity_used']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['item'].queryset = InventoryItem.objects.filter(
            item_type__in=['raw_material', 'packaging_material'], is_active=True
        )


# This creates a set of forms for adding multiple consumption items to one batch
ConsumptionFormSet = inlineformset_factory(
    ProductionBatch,
    ProductionConsumption,
    form=ProductionConsumptionForm,
    extra=3,          # Start with 3 empty rows
    can_delete=True   # Allow removing a row before saving
)