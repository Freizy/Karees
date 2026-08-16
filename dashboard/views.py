from datetime import date, timedelta

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import F, Sum, DecimalField, ExpressionWrapper, Q, Count
from django.db.models.functions import Coalesce, TruncWeek, TruncMonth, TruncYear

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

    # Chart data for stock levels
    fg_labels = [item.name for item in finished_goods]
    fg_stock = [float(item.current_stock) for item in finished_goods]
    fg_reorder = [float(item.reorder_level) for item in finished_goods]

    rm_labels = [item.name for item in raw_materials]
    rm_stock = [float(item.current_stock) for item in raw_materials]
    rm_reorder = [float(item.reorder_level) for item in raw_materials]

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
        'fg_labels': fg_labels,
        'fg_stock': fg_stock,
        'fg_reorder': fg_reorder,
        'rm_labels': rm_labels,
        'rm_stock': rm_stock,
        'rm_reorder': rm_reorder,
    }

    # --- Sales summaries ---
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    month_start = today.replace(day=1)
    year_start = today.replace(month=1, day=1)

    weekly_agg = SalesOrder.objects.filter(order_date__gte=week_start).aggregate(
        total=Coalesce(Sum('amount_paid'), 0, output_field=DecimalField()),
        count=Count('id')
    )
    monthly_agg = SalesOrder.objects.filter(order_date__gte=month_start).aggregate(
        total=Coalesce(Sum('amount_paid'), 0, output_field=DecimalField()),
        count=Count('id')
    )
    yearly_agg = SalesOrder.objects.filter(order_date__gte=year_start).aggregate(
        total=Coalesce(Sum('amount_paid'), 0, output_field=DecimalField()),
        count=Count('id')
    )

    context['weekly_sales_total'] = weekly_agg['total']
    context['weekly_sales_count'] = weekly_agg['count']
    context['monthly_sales_total'] = monthly_agg['total']
    context['monthly_sales_count'] = monthly_agg['count']
    context['yearly_sales_total'] = yearly_agg['total']
    context['yearly_sales_count'] = yearly_agg['count']

    # --- Sales trend chart (last 8 weeks) ---
    eight_weeks_ago = today - timedelta(weeks=8)
    sales_trend = (
        SalesOrder.objects.filter(order_date__gte=eight_weeks_ago)
        .annotate(period=TruncWeek('order_date'))
        .values('period')
        .annotate(total=Coalesce(Sum('amount_paid'), 0, output_field=DecimalField()))
        .order_by('period')
    )
    context['sales_trend_labels'] = [s['period'].strftime('%b %d') for s in sales_trend]
    context['sales_trend_data'] = [float(s['total']) for s in sales_trend]

    try:
        role = request.user.userprofile.role
    except AttributeError:
        role = None

    if role in FINANCE_VISIBLE_ROLES:
        unpaid_receipts = GoodsReceipt.objects.exclude(payment_status='paid').annotate(
            total_paid_db=Coalesce(Sum('payments__amount'), 0, output_field=DecimalField())
        ).annotate(
            balance_db=ExpressionWrapper(
                F('total_cost') - F('total_paid_db'),
                output_field=DecimalField()
            )
        )
        total_payables = sum(r.balance_db for r in unpaid_receipts if r.balance_db > 0)

        unpaid_orders = SalesOrder.objects.exclude(payment_status='paid').prefetch_related('items')
        total_receivables = sum(o.total_amount - o.amount_paid for o in unpaid_orders)

        context['show_finance_summary'] = True
        context['total_payables'] = total_payables
        context['total_receivables'] = total_receivables

    return render(request, 'dashboard/dashboard.html', context)