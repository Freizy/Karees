from django import forms
from .models import SupplierPayment, CustomerPayment, Expense
from procurement.models import GoodsReceipt
from sales.models import SalesOrder


class GoodsReceiptChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.receipt_number} - {obj.supplier.name} - Balance Due: GHS {obj.balance_due}"


class SalesOrderChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.order_number} - {obj.customer.name} - Balance Due: GHS {obj.balance_due}"


class SupplierPaymentForm(forms.ModelForm):
    goods_receipt = GoodsReceiptChoiceField(queryset=GoodsReceipt.objects.none())

    class Meta:
        model = SupplierPayment
        fields = ['supplier', 'goods_receipt', 'amount', 'payment_method', 'payment_date', 'reference_code', 'notes']
        widgets = {
            'payment_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['goods_receipt'].queryset = GoodsReceipt.objects.exclude(
            payment_status='paid'
        ).order_by('-date_received')


class CustomerPaymentForm(forms.ModelForm):
    sales_order = SalesOrderChoiceField(queryset=SalesOrder.objects.none())

    class Meta:
        model = CustomerPayment
        fields = ['customer', 'sales_order', 'amount', 'payment_method', 'payment_date', 'reference_code', 'notes']
        widgets = {
            'payment_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['sales_order'].queryset = SalesOrder.objects.exclude(
            payment_status='paid'
        ).order_by('-order_date')


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ['category', 'description', 'amount', 'expense_date', 'notes']
        widgets = {
            'expense_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }