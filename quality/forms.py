from django import forms
from .models import QualityCheck

class GoodsReceiptQualityCheckForm(forms.ModelForm):
    class Meta:
        model = QualityCheck
        fields = ['parameter', 'expected_value', 'actual_value', 'result', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 2}),
        }


class ProductionBatchQualityCheckForm(forms.ModelForm):
    class Meta:
        model = QualityCheck
        fields = ['parameter', 'expected_value', 'actual_value', 'result', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 2}),
        }