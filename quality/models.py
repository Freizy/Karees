from django.db import models
from django.contrib.auth.models import User
from procurement.models import GoodsReceipt
from production.models import ProductionBatch
from inventory.models import InventoryItem

class QualityCheck(models.Model):
    CHECK_TYPE_CHOICES = [
        ('raw_material_incoming', 'Raw Material - Incoming'),
        ('finished_goods', 'Finished Goods'),
    ]

    RESULT_CHOICES = [
        ('pass', 'Pass'),
        ('fail', 'Fail'),
        ('borderline', 'Borderline'),
    ]

    check_type = models.CharField(max_length=30, choices=CHECK_TYPE_CHOICES)

    related_receipt = models.OneToOneField(
        GoodsReceipt,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='quality_check'
    )
    related_batch = models.OneToOneField(
        ProductionBatch,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='quality_check'
    )

    item = models.ForeignKey(InventoryItem, on_delete=models.PROTECT)
    parameter = models.CharField(max_length=200)
    expected_value = models.CharField(max_length=200)
    actual_value = models.CharField(max_length=200)
    result = models.CharField(max_length=20, choices=RESULT_CHOICES)
    checked_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    date_checked = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"QC - {self.item.name} - {self.result}"

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.related_receipt and self.related_batch:
            raise ValidationError("A quality check cannot be linked to both a receipt and a batch. Choose one.")
        if not self.related_receipt and not self.related_batch:
            raise ValidationError("A quality check must be linked to either a receipt or a batch.")