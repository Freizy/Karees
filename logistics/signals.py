from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import ProofOfDelivery


@receiver(post_save, sender=ProofOfDelivery)
def auto_complete_dispatch(sender, instance, created, **kwargs):
    dispatch = instance.dispatch
    if dispatch.status != 'delivered':
        dispatch.status = 'delivered'
        dispatch.actual_delivery_date = instance.delivery_date
        dispatch.save()
