from datetime import timedelta
from decimal import Decimal

from django.shortcuts import render
from django.utils import timezone
from django.db.models import Sum, Count, Q, F

from accounts.decorators import role_required
from inventory.models import InventoryItem
from procurement.models import GoodsReceipt
from production.models import ProductionBatch
from quality.models import QualityCheck
from sales.models import SalesOrder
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
    role = request.user.userprofile.role
    return render(request, 'reports/reports_home.html', {'role': role})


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
    return {'rows': rows, 'low_stock_count': low_stock_count, 'stock_value': stock_value}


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

    total_sales = sum(o.total_amount for o in orders)
    total_collected = sum(o.amount_paid or Decimal('0') for o in orders)
    outstanding = sum(o.balance_due for o in orders)

    return {
        'start_date': start_date,
        'end_date': end_date,
        'orders': orders.order_by('-order_date'),
        'total_sales': total_sales,
        'total_collected': total_collected,
        'outstanding': outstanding,
        'order_count': orders.count(),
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
    receipts = GoodsReceipt.objects.exclude(payment_status='paid').select_related('supplier', 'item')
    rows = []
    total = Decimal('0')
    for r in receipts:
        bal = r.balance_due
        if bal > 0:
            rows.append({'receipt': r, 'balance': bal})
            total += bal
    return {'rows': rows, 'total': total}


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
    return {'rows': rows, 'total': total}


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