from django.db import models, transaction, IntegrityError
from django.contrib.auth.models import User
from inventory.models import InventoryItem

class ProductionBatch(models.Model):
    STATUS_CHOICES = [
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('quality_hold', 'Quality Hold'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    batch_number = models.CharField(max_length=50, unique=True, blank=True)
    finished_product = models.ForeignKey(
        InventoryItem, 
        on_delete=models.PROTECT, 
        limit_choices_to={'item_type': 'finished_good'},
        related_name='production_batches'
    )
    quantity_produced = models.PositiveIntegerField()
    date_produced = models.DateField()
    supervised_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='in_progress')
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.batch_number:
            for _ in range(10):
                try:
                    with transaction.atomic():
                        last = ProductionBatch.objects.order_by('-id').select_for_update().first()
                        next_id = (last.id + 1) if last else 1
                        self.batch_number = f"PB-{next_id:05d}"
                        super().save(*args, **kwargs)
                        return
                except IntegrityError:
                    continue
            raise ValueError("Could not generate a unique batch number after 10 attempts")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.batch_number} - {self.finished_product.name} ({self.quantity_produced} units)"


class ProductionConsumption(models.Model):
    batch = models.ForeignKey(ProductionBatch, on_delete=models.CASCADE, related_name='consumptions')
    item = models.ForeignKey(
        InventoryItem, 
        on_delete=models.PROTECT,
        limit_choices_to={'item_type__in': ['raw_material', 'packaging_material']}
    )
    quantity_used = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.batch.batch_number} - {self.item.name}: {self.quantity_used}"