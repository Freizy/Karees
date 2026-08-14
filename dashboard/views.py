from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import F
from inventory.models import InventoryItem
from procurement.models import GoodsReceipt
from sales.models import SalesOrder

FINANCE_VISIBLE_ROLES = ['admin', 'manager', 'accountant']

@login_required
def dashboard_view(request):
    low_stock_items = InventoryItem.objects.filter(current_stock__lte=F('reorder_level'), is_active=True)
    finished_goods = InventoryItem.objects.filter(item_type='finished_good', is_active=True)
    raw_materials = InventoryItem.objects.filter(item_type='raw_material', is_active=True)

    context = {
        'low_stock_items': low_stock_items,
        'finished_goods': finished_goods,
        'raw_materials': raw_materials,
        'show_finance_summary': False,
    }

    try:
        role = request.user.userprofile.role
    except AttributeError:
        role = None

    if role in FINANCE_VISIBLE_ROLES:
        unpaid_receipts = GoodsReceipt.objects.exclude(payment_status='paid')
        total_payables = sum(r.balance_due for r in unpaid_receipts)

        unpaid_orders = SalesOrder.objects.exclude(payment_status='paid')
        total_receivables = sum(o.balance_due for o in unpaid_orders)

        context['show_finance_summary'] = True
        context['total_payables'] = total_payables
        context['total_receivables'] = total_receivables

    return render(request, 'dashboard/dashboard.html', context)