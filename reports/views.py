import json
from datetime import timedelta, date
from decimal import Decimal

from django.shortcuts import render
from django.utils import timezone
from django.db.models import Sum, Count, Q, F, DecimalField, ExpressionWrapper
from django.db.models.functions import Coalesce

from accounts.decorators import role_required
from inventory.models import InventoryItem
from procurement.models import GoodsReceipt
from production.models import ProductionBatch
from quality.models import QualityCheck
from sales.models import SalesOrder, SalesOrderItem
from finance.models import Expense
from .utils import render_to_pdf


def _date_range(request, default_days=30):
    today = timezone.now().date()
    start = request.GET.get('start')
    end = request.GET.get('end')
    try:
        start_date = timezone.datetime.strptime(start, '%Y-%m-%d').date() if start else today - timedelta(days=default_days)
        end_date = timezone.datetime.strptime(end, '%Y-%m-%d').date() if end else today
    except ValueError:
        start_date = today - timedelta(days=default_days)
        end_date = today
    return start_date, end_date


@role_required('warehouse', 'production', 'lab', 'sales', 'accountant')
def reports_home(request):
    return render(request, 'reports/reports_home.html')


# ---------------- INVENTORY ----------------

def _inventory_context():
    items = InventoryItem.objects.filter(is_active=True).order_by('item_type', 'name')
    rows = []
    stock_value = Decimal('0')
    low_stock_count = 0
    for i in items:
        value = (i.current_stock or Decimal('0')) * (i.unit_cost or Decimal('0'))
        stock_value += value
        is_low = i.current_stock <= i.reorder_level
        if is_low:
            low_stock_count += 1
        rows.append({'item': i, 'value': value, 'is_low': is_low})

    # Chart data: stock levels by item
    chart_labels = [i.name for i in items]
    chart_stock = [float(i.current_stock) for i in items]
    chart_reorder = [float(i.reorder_level) for i in items]

    # Chart data: stock value by item type
    type_labels = []
    type_values = []
    for type_key, type_label in InventoryItem.ITEM_TYPE_CHOICES:
        type_value = sum(
            float(r['value']) for r in rows if r['item'].item_type == type_key
        )
        if type_value > 0:
            type_labels.append(type_label)
            type_values.append(type_value)

    return {
        'rows': rows,
        'low_stock_count': low_stock_count,
        'stock_value': stock_value,
        'chart_labels': chart_labels,
        'chart_stock': chart_stock,
        'chart_reorder': chart_reorder,
        'type_labels': type_labels,
        'type_values': type_values,
    }


@role_required('warehouse')
def inventory_report(request):
    return render(request, 'reports/inventory_report.html', _inventory_context())


@role_required('warehouse')
def inventory_report_pdf(request):
    return render_to_pdf('reports/inventory_report_pdf.html', _inventory_context(), 'inventory_report.pdf')


# ---------------- PRODUCTION ----------------

def _production_context(request):
    start_date, end_date = _date_range(request)
    batches = ProductionBatch.objects.filter(
        date_produced__range=[start_date, end_date]
    ).select_related('finished_product')

    by_product = list(
        batches.filter(status='approved')
        .values('finished_product__name')
        .annotate(total_qty=Sum('quantity_produced'), batch_count=Count('id'))
        .order_by('-total_qty')
    )

    chart_labels = [row['finished_product__name'] for row in by_product]
    chart_values = [row['total_qty'] for row in by_product]

    return {
        'start_date': start_date,
        'end_date': end_date,
        'batches': batches.order_by('-date_produced'),
        'by_product': by_product,
        'chart_labels': chart_labels,
        'chart_values': chart_values,
        'total_approved': batches.filter(status='approved').count(),
        'total_rejected': batches.filter(status='rejected').count(),
        'total_pending': batches.exclude(status__in=['approved', 'rejected']).count(),
    }


@role_required('production')
def production_report(request):
    return render(request, 'reports/production_report.html', _production_context(request))


@role_required('production')
def production_report_pdf(request):
    context = _production_context(request)
    return render_to_pdf('reports/production_report_pdf.html', context, 'production_report.pdf')


# ---------------- QUALITY ----------------

def _quality_context(request):
    start_date, end_date = _date_range(request)
    checks = QualityCheck.objects.filter(
        date_checked__date__range=[start_date, end_date]
    ).select_related('item', 'checked_by')

    totals = checks.aggregate(
        total=Count('id'),
        passed=Count('id', filter=Q(result='pass')),
        failed=Count('id', filter=Q(result='fail')),
        borderline=Count('id', filter=Q(result='borderline')),
    )
    total = totals['total'] or 0
    pass_rate = (totals['passed'] / total * 100) if total else 0

    return {
        'start_date': start_date,
        'end_date': end_date,
        'checks': checks.order_by('-date_checked'),
        'totals': totals,
        'pass_rate': pass_rate,
    }


@role_required('lab')
def quality_report(request):
    return render(request, 'reports/quality_report.html', _quality_context(request))


@role_required('lab')
def quality_report_pdf(request):
    context = _quality_context(request)
    return render_to_pdf('reports/quality_report_pdf.html', context, 'quality_report.pdf')


# ---------------- SALES ----------------

def _sales_context(request):
    start_date, end_date = _date_range(request)
    orders = SalesOrder.objects.filter(
        order_date__range=[start_date, end_date]
    ).select_related('customer').prefetch_related('items', 'payments')

    # Compute totals at DB level to avoid N+1
    order_ids = list(orders.values_list('id', flat=True))
    order_items_qs = SalesOrderItem.objects.filter(order_id__in=order_ids)
    order_items = order_items_qs.aggregate(
        total_sales=Sum(F('quantity') * F('unit_price'), output_field=DecimalField())
    )
    total_sales = order_items['total_sales'] or Decimal('0')
    total_collected = orders.aggregate(total=Coalesce(Sum('amount_paid'), 0, output_field=DecimalField()))['total']
    outstanding = total_sales - total_collected

    # --- Per-item aggregation ---
    item_data = (
        order_items_qs
        .values('item__name')
        .annotate(
            qty_sold=Sum('quantity'),
            revenue=Sum(F('quantity') * F('unit_price'), output_field=DecimalField()),
        )
        .order_by('-revenue')
    )
    item_labels = [d['item__name'] for d in item_data]
    item_qty = [int(d['qty_sold']) for d in item_data]
    item_revenue = [float(d['revenue']) for d in item_data]

    # Chart data: payment status distribution
    status_counts = orders.values('payment_status').annotate(count=Count('id'))
    status_map = {'paid': 0, 'partially_paid': 0, 'unpaid': 0}
    for s in status_counts:
        status_map[s['payment_status']] = s['count']
    status_labels = ['Paid', 'Partially Paid', 'Unpaid']
    status_values = [status_map['paid'], status_map['partially_paid'], status_map['unpaid']]

    return {
        'start_date': start_date,
        'end_date': end_date,
        'orders': orders.order_by('-order_date'),
        'total_sales': total_sales,
        'total_collected': total_collected,
        'outstanding': outstanding,
        'order_count': orders.count(),
        'item_labels': item_labels,
        'item_qty': item_qty,
        'item_revenue': item_revenue,
        'status_labels': status_labels,
        'status_values': status_values,
    }


@role_required('sales', 'accountant')
def sales_report(request):
    return render(request, 'reports/sales_report.html', _sales_context(request))


@role_required('sales', 'accountant')
def sales_report_pdf(request):
    context = _sales_context(request)
    return render_to_pdf('reports/sales_report_pdf.html', context, 'sales_report.pdf')


# ---------------- PAYABLES ----------------

def _payables_context():
    receipts = GoodsReceipt.objects.exclude(payment_status='paid').select_related('supplier', 'item').annotate(
        total_paid_db=Coalesce(Sum('payments__amount'), 0, output_field=DecimalField())
    ).annotate(
        balance_db=ExpressionWrapper(
            F('total_cost') - F('total_paid_db'),
            output_field=DecimalField()
        )
    ).filter(balance_db__gt=0)
    rows = [{'receipt': r, 'balance': r.balance_db} for r in receipts]
    total = sum(r['balance'] for r in rows)

    # Chart data: balance by supplier (aggregated)
    supplier_balances = {}
    for r in rows:
        name = r['receipt'].supplier.name
        supplier_balances[name] = supplier_balances.get(name, Decimal('0')) + r['balance']
    chart_labels = list(supplier_balances.keys())
    chart_values = [float(v) for v in supplier_balances.values()]

    return {
        'rows': rows,
        'total': total,
        'chart_labels': chart_labels,
        'chart_values': chart_values,
    }


@role_required('accountant')
def payables_report(request):
    return render(request, 'reports/payables_report.html', _payables_context())


@role_required('accountant')
def payables_report_pdf(request):
    return render_to_pdf('reports/payables_report_pdf.html', _payables_context(), 'payables_report.pdf')


# ---------------- RECEIVABLES ----------------

def _receivables_context():
    orders = SalesOrder.objects.exclude(payment_status='paid').select_related('customer').prefetch_related('items', 'payments')
    rows = []
    total = Decimal('0')
    for o in orders:
        bal = o.balance_due
        if bal > 0:
            rows.append({'order': o, 'balance': bal})
            total += bal

    # Chart data: balance by customer (aggregated)
    customer_balances = {}
    for r in rows:
        name = r['order'].customer.name
        customer_balances[name] = customer_balances.get(name, Decimal('0')) + r['balance']
    chart_labels = list(customer_balances.keys())
    chart_values = [float(v) for v in customer_balances.values()]

    return {
        'rows': rows,
        'total': total,
        'chart_labels': chart_labels,
        'chart_values': chart_values,
    }


@role_required('accountant')
def receivables_report(request):
    return render(request, 'reports/receivables_report.html', _receivables_context())


@role_required('accountant')
def receivables_report_pdf(request):
    return render_to_pdf('reports/receivables_report_pdf.html', _receivables_context(), 'receivables_report.pdf')


# ---------------- EXPENSES ----------------

def _expense_context(request):
    start_date, end_date = _date_range(request)
    expenses = Expense.objects.filter(expense_date__range=[start_date, end_date])
    by_category = list(
        expenses.values('category')
        .annotate(total=Sum('amount'), count=Count('id'))
        .order_by('-total')
    )
    grand_total = expenses.aggregate(t=Sum('amount'))['t'] or Decimal('0')

    chart_labels = [row['category'] for row in by_category]
    chart_values = [float(row['total']) for row in by_category]

    return {
        'start_date': start_date,
        'end_date': end_date,
        'expenses': expenses.order_by('-expense_date'),
        'by_category': by_category,
        'grand_total': grand_total,
        'chart_labels': chart_labels,
        'chart_values': chart_values,
    }


@role_required('accountant')
def expense_report(request):
    return render(request, 'reports/expense_report.html', _expense_context(request))


@role_required('accountant')
def expense_report_pdf(request):
    context = _expense_context(request)
    return render_to_pdf('reports/expense_report_pdf.html', context, 'expense_report.pdf')


# ---------------- LOGISTICS ----------------

def _logistics_trip_context(request):
    from logistics.models import Dispatch
    start_date, end_date = _date_range(request)
    dispatches = Dispatch.objects.filter(
        dispatch_date__range=[start_date, end_date]
    ).select_related('customer', 'truck', 'driver')

    total_revenue = dispatches.aggregate(
        total=Coalesce(Sum('quoted_price'), 0, output_field=DecimalField())
    )['total']
    total_expenses = dispatches.aggregate(
        total=Coalesce(Sum('expenses__amount'), 0, output_field=DecimalField())
    )['total']
    delivered = dispatches.filter(status='delivered').count()
    in_transit = dispatches.filter(status='in_transit').count()
    cancelled = dispatches.filter(status='cancelled').count()

    # Per-driver summary
    driver_data = (
        dispatches.values('driver__first_name', 'driver__username')
        .annotate(
            trips=Count('id'),
            revenue=Coalesce(Sum('quoted_price'), 0, output_field=DecimalField()),
        )
        .order_by('-revenue')
    )
    driver_labels = [d['driver__first_name'] or d['driver__username'] for d in driver_data]
    driver_revenue = [float(d['revenue']) for d in driver_data]
    driver_trips = [d['trips'] for d in driver_data]

    return {
        'start_date': start_date,
        'end_date': end_date,
        'dispatches': dispatches.order_by('-dispatch_date'),
        'total_revenue': total_revenue,
        'total_expenses': total_expenses,
        'profit': total_revenue - total_expenses,
        'delivered': delivered,
        'in_transit': in_transit,
        'cancelled': cancelled,
        'total_trips': dispatches.count(),
        'driver_labels': driver_labels,
        'driver_revenue': driver_revenue,
        'driver_trips': driver_trips,
    }


@role_required('admin', 'manager', 'logistics')
def logistics_trip_report(request):
    return render(request, 'reports/logistics_trip_report.html', _logistics_trip_context(request))


@role_required('admin', 'manager', 'logistics')
def logistics_trip_report_pdf(request):
    context = _logistics_trip_context(request)
    return render_to_pdf('reports/logistics_trip_report_pdf.html', context, 'logistics_trip_report.pdf')


def _logistics_expense_context(request):
    from logistics.models import TripExpense, Dispatch
    start_date, end_date = _date_range(request)
    expenses = TripExpense.objects.filter(
        dispatch__dispatch_date__range=[start_date, end_date]
    ).select_related('dispatch', 'recorded_by')

    by_type = expenses.values('expense_type').annotate(
        total=Coalesce(Sum('amount'), 0, output_field=DecimalField()),
        count=Count('id'),
    ).order_by('-total')
    type_labels = [dict(TripExpense.EXPENSE_TYPE_CHOICES).get(d['expense_type'], d['expense_type']) for d in by_type]
    type_totals = [float(d['total']) for d in by_type]

    grand_total = expenses.aggregate(total=Coalesce(Sum('amount'), 0, output_field=DecimalField()))['total']

    return {
        'start_date': start_date,
        'end_date': end_date,
        'expenses': expenses.order_by('-created_at'),
        'grand_total': grand_total,
        'type_labels': type_labels,
        'type_totals': type_totals,
    }


@role_required('admin', 'manager', 'logistics')
def logistics_expense_report(request):
    return render(request, 'reports/logistics_expense_report.html', _logistics_expense_context(request))


@role_required('admin', 'manager', 'logistics')
def logistics_expense_report_pdf(request):
    context = _logistics_expense_context(request)
    return render_to_pdf('reports/logistics_expense_report_pdf.html', context, 'logistics_expense_report.pdf')


def _logistics_profitability_context(request):
    from logistics.models import Dispatch
    start_date, end_date = _date_range(request)
    dispatches = Dispatch.objects.filter(
        dispatch_date__range=[start_date, end_date],
        status='delivered',
    ).select_related('customer', 'truck', 'driver')

    rows = []
    for d in dispatches:
        expenses = d.total_expenses
        rows.append({
            'dispatch': d,
            'revenue': d.quoted_price,
            'expenses': expenses,
            'profit': d.quoted_price - expenses,
        })

    total_revenue = sum(r['revenue'] for r in rows)
    total_expenses = sum(r['expenses'] for r in rows)

    # Per-route profitability
    route_data = (
        dispatches.values('route__name')
        .annotate(
            trips=Count('id'),
            revenue=Coalesce(Sum('quoted_price'), 0, output_field=DecimalField()),
            expenses=Coalesce(Sum('expenses__amount'), 0, output_field=DecimalField()),
        )
        .order_by('-revenue')
    )
    route_labels = [d['route__name'] or 'No Route' for d in route_data]
    route_profit = [float(d['revenue'] - d['expenses']) for d in route_data]

    return {
        'start_date': start_date,
        'end_date': end_date,
        'rows': rows,
        'total_revenue': total_revenue,
        'total_expenses': total_expenses,
        'total_profit': total_revenue - total_expenses,
        'route_labels': route_labels,
        'route_profit': route_profit,
    }


@role_required('admin', 'manager', 'logistics')
def logistics_profitability_report(request):
    return render(request, 'reports/logistics_profitability_report.html', _logistics_profitability_context(request))


@role_required('admin', 'manager', 'logistics')
def logistics_profitability_report_pdf(request):
    context = _logistics_profitability_context(request)
    return render_to_pdf('reports/logistics_profitability_report_pdf.html', context, 'logistics_profitability.pdf')