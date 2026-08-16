from django.db import models, transaction, IntegrityError
from django.contrib.auth.models import User
from procurement.models import Supplier, GoodsReceipt
from sales.models import Customer, SalesOrder

PAYMENT_METHOD_CHOICES = [
    ('cash', 'Cash'),
    ('bank_transfer', 'Bank Transfer'),
    ('mtn_momo', 'MTN Mobile Money'),
    ('vodafone_cash', 'Vodafone Cash'),
    ('airteltigo_money', 'AirtelTigo Money'),
    ('cheque', 'Cheque'),
]

class SupplierPayment(models.Model):
    """Money WE pay OUT to suppliers (Accounts Payable)"""
    payment_number = models.CharField(max_length=50, unique=True, blank=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name='payments')
    goods_receipt = models.ForeignKey(
        GoodsReceipt, 
        on_delete=models.PROTECT, 
        related_name='payments',
        help_text="Which delivery this payment is for"
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=30, choices=PAYMENT_METHOD_CHOICES)
    payment_date = models.DateField()
    reference_code = models.CharField(max_length=100, blank=True, null=True, help_text="MoMo transaction ID, cheque number, etc.")
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.payment_number:
            for _ in range(10):
                try:
                    with transaction.atomic():
                        last = SupplierPayment.objects.order_by('-id').select_for_update().first()
                        next_id = (last.id + 1) if last else 1
                        self.payment_number = f"SP-{next_id:05d}"
                        super().save(*args, **kwargs)
                        return
                except IntegrityError:
                    continue
            raise ValueError("Could not generate a unique payment number after 10 attempts")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.payment_number} - {self.supplier.name} - GHS {self.amount}"


class CustomerPayment(models.Model):
    """Money WE receive FROM customers (Accounts Receivable)"""
    payment_number = models.CharField(max_length=50, unique=True, blank=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='payments')
    sales_order = models.ForeignKey(
        SalesOrder, 
        on_delete=models.PROTECT, 
        related_name='payments',
        help_text="Which order this payment is for"
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=30, choices=PAYMENT_METHOD_CHOICES)
    payment_date = models.DateField()
    reference_code = models.CharField(max_length=100, blank=True, null=True)
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.payment_number:
            for _ in range(10):
                try:
                    with transaction.atomic():
                        last = CustomerPayment.objects.order_by('-id').select_for_update().first()
                        next_id = (last.id + 1) if last else 1
                        self.payment_number = f"CP-{next_id:05d}"
                        super().save(*args, **kwargs)
                        return
                except IntegrityError:
                    continue
            raise ValueError("Could not generate a unique payment number after 10 attempts")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.payment_number} - {self.customer.name} - GHS {self.amount}"


class Expense(models.Model):
    """Operating costs not tied to inventory - rent, wages, utilities, transport, etc."""
    CATEGORY_CHOICES = [
        ('rent', 'Rent'),
        ('utilities', 'Utilities'),
        ('wages', 'Wages/Salaries'),
        ('transport', 'Transport/Logistics'),
        ('maintenance', 'Equipment Maintenance'),
        ('office_supplies', 'Office Supplies'),
        ('other', 'Other'),
    ]

    expense_number = models.CharField(max_length=50, unique=True, blank=True)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES)
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    expense_date = models.DateField()
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.expense_number:
            for _ in range(10):
                try:
                    with transaction.atomic():
                        last = Expense.objects.order_by('-id').select_for_update().first()
                        next_id = (last.id + 1) if last else 1
                        self.expense_number = f"EXP-{next_id:05d}"
                        super().save(*args, **kwargs)
                        return
                except IntegrityError:
                    continue
            raise ValueError("Could not generate a unique expense number after 10 attempts")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.expense_number} - {self.category} - GHS {self.amount}"