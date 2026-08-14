from decimal import Decimal

def recalculate_receipt_payment_status(goods_receipt):
    total_paid = sum(p.amount for p in goods_receipt.payments.all())
    
    if total_paid <= 0:
        goods_receipt.payment_status = 'unpaid'
    elif total_paid < goods_receipt.total_cost:
        goods_receipt.payment_status = 'partially_paid'
    else:
        goods_receipt.payment_status = 'paid'
        goods_receipt.payment_date = goods_receipt.payments.order_by('-payment_date').first().payment_date
    
    goods_receipt.save()


def recalculate_order_payment_status(sales_order):
    total_paid = sum(p.amount for p in sales_order.payments.all())
    sales_order.amount_paid = total_paid
    
    if total_paid <= 0:
        sales_order.payment_status = 'unpaid'
    elif total_paid < sales_order.total_amount:
        sales_order.payment_status = 'partially_paid'
    else:
        sales_order.payment_status = 'paid'
    
    sales_order.save()