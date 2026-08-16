from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import GoodsReceipt
from inventory.models import InventoryItem, InventoryTransaction

@receiver(post_save, sender=GoodsReceipt)
def update_stock_on_approval(sender, instance, created, **kwargs):
    if instance.quality_status == 'approved':
        # Check if a transaction already exists for this receipt (avoid duplicate stock-ins)
        already_processed = InventoryTransaction.objects.filter(
            reference_type='goods_receipt',
            reference_id=instance.id
        ).exists()

        if not already_processed:
            with transaction.atomic():
                # Create the transaction record
                InventoryTransaction.objects.create(
                    item=instance.item,
                    transaction_type='stock_in',
                    quantity=instance.quantity,
                    reference_type='goods_receipt',
                    reference_id=instance.id,
                    performed_by=instance.recorded_by,
                    notes=f"Auto stock-in from {instance.receipt_number}"
                )

                # Update the actual stock level
                item = instance.item
                item.current_stock += instance.quantity
                item.unit_cost = instance.unit_cost  # update to latest cost
                item.save()