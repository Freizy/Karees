# # No longer used - dispatch logic now runs via SalesOrderAdmin.save_related()
# # See sales/services.py


# from django.db.models.signals import post_save
# from django.dispatch import receiver
# from .models import SalesOrder
# from inventory.models import InventoryTransaction

# @receiver(post_save, sender=SalesOrder)
# def process_dispatch(sender, instance, created, **kwargs):
#     if instance.status == 'dispatched':
#         already_processed = InventoryTransaction.objects.filter(
#             reference_type='sale',
#             reference_id=instance.id
#         ).exists()

#         if not already_processed:
#             # Check stock sufficiency for ALL items first, before touching anything
#             insufficient_items = []
#             for order_item in instance.items.all():
#                 if order_item.item.current_stock < order_item.quantity:
#                     insufficient_items.append(
#                         f"{order_item.item.name} (need {order_item.quantity}, have {order_item.item.current_stock})"
#                     )

#             if insufficient_items:
#                 # Not enough stock — revert status, record why, don't touch inventory
#                 instance.status = 'confirmed'
#                 instance.notes = (instance.notes or '') + \
#                     f"\n[AUTO] Dispatch blocked - insufficient stock: {', '.join(insufficient_items)}"
#                 instance.save()
#             else:
#                 # Enough stock for everything — proceed with dispatch
#                 for order_item in instance.items.all():
#                     InventoryTransaction.objects.create(
#                         item=order_item.item,
#                         transaction_type='stock_out',
#                         quantity=order_item.quantity,
#                         reference_type='sale',
#                         reference_id=instance.id,
#                         performed_by=instance.created_by,
#                         notes=f"Dispatched for order {instance.order_number}"
#                     )
#                     item = order_item.item
#                     item.current_stock -= order_item.quantity
#                     item.save()