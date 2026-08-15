from datetime import date

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import F

from inventory.models import InventoryItem
from procurement.models import GoodsReceipt
from sales.models import SalesOrder
from hr.models import Attendance
from hr.utils import close_stale_attendance, get_active_leave

FINANCE_VISIBLE_ROLES = ['admin', 'manager', 'accountant']


@login_required
def dashboard_view(request):
    low_stock_items = InventoryItem.objects.filter(current_stock__lte=F('reorder_level'), is_active=True)
    finished_goods = InventoryItem.objects.filter(item_type='finished_good', is_active=True)
    raw_materials = InventoryItem.objects.filter(item_type='raw_material', is_active=True)

    # --- Attendance widget data ---
    close_stale_attendance(user=request.user)
    today = date.today()
    today_attendance = Attendance.objects.filter(user=request.user, date=today).first()
    active_leave = get_active_leave(request.user, today)

    context = {
        'low_stock_items': low_stock_items,
        'finished_goods': finished_goods,
        'raw_materials': raw_materials,
        'show_finance_summary': False,
        'today_attendance': today_attendance,
        'active_leave': active_leave,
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