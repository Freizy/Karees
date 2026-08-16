from django.db import models, transaction, IntegrityError
from django.contrib.auth.models import User

class Supplier(models.Model):
    SUPPLIER_TYPE_CHOICES = [
        ('raw_material', 'Raw Material Supplier'),
        ('packaging_material', 'Packaging Material Supplier'),
    ]

    MOMO_CHOICES = [
        ('none', 'None'),
        ('mtn', 'MTN Mobile Money'),
        ('vodafone', 'Vodafone Cash'),
        ('airteltigo', 'AirtelTigo Money'),
    ]

    name = models.CharField(max_length=200)
    supplier_type = models.CharField(max_length=30, choices=SUPPLIER_TYPE_CHOICES)
    phone = models.CharField(max_length=20, blank=True, null=True)
    momo_provider = models.CharField(max_length=20, choices=MOMO_CHOICES, default='none')
    location = models.CharField(max_length=200, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class SupplierItem(models.Model):
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name='supplied_items')
    item = models.ForeignKey('inventory.InventoryItem', on_delete=models.CASCADE)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        unique_together = ('supplier', 'item')

    def __str__(self):
        return f"{self.supplier.name} supplies {self.item.name} @ {self.unit_price}"


class GoodsReceipt(models.Model):
    QUALITY_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    PAYMENT_STATUS_CHOICES = [
        ('unpaid', 'Unpaid'),
        ('partially_paid', 'Partially Paid'),
        ('paid', 'Paid'),
    ]

    receipt_number = models.CharField(max_length=50, unique=True, blank=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT)
    item = models.ForeignKey('inventory.InventoryItem', on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2)
    total_cost = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    date_received = models.DateField()
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    quality_status = models.CharField(max_length=20, choices=QUALITY_STATUS_CHOICES, default='pending')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='unpaid')
    payment_date = models.DateField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)

    def save(self, *args, **kwargs):
        self.total_cost = self.quantity * self.unit_cost

        if not self.receipt_number:
            for _ in range(10):
                try:
                    with transaction.atomic():
                        last = GoodsReceipt.objects.order_by('-id').select_for_update().first()
                        next_id = (last.id + 1) if last else 1
                        self.receipt_number = f"GR-{next_id:05d}"
                        super().save(*args, **kwargs)
                        return
                except IntegrityError:
                    continue
            raise ValueError("Could not generate a unique receipt number after 10 attempts")

        super().save(*args, **kwargs)

    @property
    def total_paid(self):
        return sum(p.amount for p in self.payments.all())

    @property
    def balance_due(self):
        return self.total_cost - self.total_paid

    def __str__(self):
        return f"{self.receipt_number} - {self.item.name} from {self.supplier.name}"