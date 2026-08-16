from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import ProductionBatch
from inventory.models import InventoryTransaction

@receiver(post_save, sender=ProductionBatch)
def process_batch_completion(sender, instance, created, **kwargs):
    if instance.status == 'approved':
        already_processed = InventoryTransaction.objects.filter(
            reference_type='production',
            reference_id=instance.id
        ).exists()

        if not already_processed:
            with transaction.atomic():
                # Step 1: Deduct all consumed materials (raw + packaging)
                for consumption in instance.consumptions.all():
                    InventoryTransaction.objects.create(
                        item=consumption.item,
                        transaction_type='stock_out',
                        quantity=consumption.quantity_used,
                        reference_type='production',
                        reference_id=instance.id,
                        performed_by=instance.supervised_by,
                        notes=f"Consumed in batch {instance.batch_number}"
                    )
                    item = consumption.item
                    item.current_stock -= consumption.quantity_used
                    item.save()

                # Step 2: Add finished goods to stock
                InventoryTransaction.objects.create(
                    item=instance.finished_product,
                    transaction_type='stock_in',
                    quantity=instance.quantity_produced,
                    reference_type='production',
                    reference_id=instance.id,
                    performed_by=instance.supervised_by,
                    notes=f"Produced in batch {instance.batch_number}"
                )
                finished_item = instance.finished_product
                finished_item.current_stock += instance.quantity_produced
                finished_item.save()