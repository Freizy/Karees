from django.db import transaction
from inventory.models import InventoryTransaction

def process_dispatch(order):
    if order.status != 'dispatched':
        return

    already_processed = InventoryTransaction.objects.filter(
        reference_type='sale',
        reference_id=order.id
    ).exists()

    if already_processed:
        return

    insufficient_items = []
    for order_item in order.items.all():
        if order_item.item.current_stock < order_item.quantity:
            insufficient_items.append(
                f"{order_item.item.name} (need {order_item.quantity}, have {order_item.item.current_stock})"
            )

    if insufficient_items:
        order.status = 'confirmed'
        order.notes = (order.notes or '') + \
            f"\n[AUTO] Dispatch blocked - insufficient stock: {', '.join(insufficient_items)}"
        order.save()
    else:
        with transaction.atomic():
            for order_item in order.items.all():
                InventoryTransaction.objects.create(
                    item=order_item.item,
                    transaction_type='stock_out',
                    quantity=order_item.quantity,
                    reference_type='sale',
                    reference_id=order.id,
                    performed_by=order.created_by,
                    notes=f"Dispatched for order {order.order_number}"
                )
                item = order_item.item
                item.current_stock -= order_item.quantity
                item.save()