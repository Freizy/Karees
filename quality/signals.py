from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import QualityCheck

@receiver(post_save, sender=QualityCheck)
def enforce_quality_result(sender, instance, created, **kwargs):
    
    # Case 1: Linked to a Goods Receipt
    if instance.related_receipt:
        receipt = instance.related_receipt
        if instance.result == 'fail':
            if receipt.quality_status != 'rejected':
                receipt.quality_status = 'rejected'
                receipt.save()
        elif instance.result == 'pass':
            if receipt.quality_status != 'approved':
                receipt.quality_status = 'approved'
                receipt.save()
        # 'borderline' results leave status as 'pending' — requires human decision

    # Case 2: Linked to a Production Batch
    if instance.related_batch:
        batch = instance.related_batch
        if instance.result == 'fail':
            if batch.status != 'rejected':
                batch.status = 'rejected'
                batch.save()
        elif instance.result == 'pass':
            if batch.status != 'approved':
                batch.status = 'approved'
                batch.save()
        # 'borderline' leaves batch status as 'quality_hold' — human must review