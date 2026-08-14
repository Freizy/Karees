from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import SupplierPayment, CustomerPayment
from .services import recalculate_receipt_payment_status, recalculate_order_payment_status

@receiver(post_save, sender=SupplierPayment)
def update_receipt_status_on_payment(sender, instance, **kwargs):
    recalculate_receipt_payment_status(instance.goods_receipt)

@receiver(post_delete, sender=SupplierPayment)
def update_receipt_status_on_payment_delete(sender, instance, **kwargs):
    recalculate_receipt_payment_status(instance.goods_receipt)

@receiver(post_save, sender=CustomerPayment)
def update_order_status_on_payment(sender, instance, **kwargs):
    recalculate_order_payment_status(instance.sales_order)

@receiver(post_delete, sender=CustomerPayment)
def update_order_status_on_payment_delete(sender, instance, **kwargs):
    recalculate_order_payment_status(instance.sales_order)