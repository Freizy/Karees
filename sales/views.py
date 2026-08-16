import base64
from pathlib import Path

from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from .services import process_dispatch
from .models import SalesOrder, Customer
from .forms import SalesOrderForm, SalesOrderItemFormSet, CustomerForm
from accounts.decorators import role_required
from reports.utils import render_to_pdf


def get_logo_data_uri():
    for candidate in [
        Path(settings.BASE_DIR) / 'static' / 'img' / 'logo.png',
        Path(settings.BASE_DIR) / 'static' / 'img' / 'Logo.png',
    ]:
        if candidate.exists():
            encoded = base64.b64encode(candidate.read_bytes()).decode('ascii')
            return f'data:image/png;base64,{encoded}'
    return ''

@login_required
def sales_order_list(request):
    orders = SalesOrder.objects.select_related('customer').order_by('-order_date')
    paginator = Paginator(orders, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'sales/sales_order_list.html', {'page_obj': page_obj})


@login_required
def sales_order_create(request):
    if request.method == 'POST':
        form = SalesOrderForm(request.POST)
        formset = SalesOrderItemFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            order = form.save(commit=False)
            order.created_by = request.user
            order.save()

            formset.instance = order
            formset.save()

            # Check stock availability and warn (but don't block creation - just informs)
            warnings = []
            for item in order.items.all():
                if item.item.current_stock < item.quantity:
                    warnings.append(f"{item.item.name}: only {item.item.current_stock} in stock, order needs {item.quantity}")

            if warnings:
                messages.warning(request, f"Order {order.order_number} created, but stock may be insufficient: " + "; ".join(warnings))
            else:
                messages.success(request, f"Order {order.order_number} created successfully. Stock is sufficient for dispatch.")

            return redirect('sales_order_detail', pk=order.pk)
    else:
        form = SalesOrderForm()
        formset = SalesOrderItemFormSet()

    return render(request, 'sales/sales_order_form.html', {
        'form': form,
        'formset': formset,
    })


@login_required
def sales_order_detail(request, pk):
    order = get_object_or_404(SalesOrder, pk=pk)
    stock_check = []
    for item in order.items.all():
        stock_check.append({
            'item': item,
            'sufficient': item.item.current_stock >= item.quantity,
        })
    return render(request, 'sales/sales_order_detail.html', {'order': order, 'stock_check': stock_check})


@login_required
def sales_order_dispatch(request, pk):
    order = get_object_or_404(SalesOrder, pk=pk)
    order.status = 'dispatched'
    order.save()
    process_dispatch(order)
    order.refresh_from_db()

    if order.status == 'dispatched':
        messages.success(request, f"Order {order.order_number} dispatched successfully. Stock updated.")
    else:
        messages.error(request, f"Dispatch blocked for {order.order_number} due to insufficient stock. See notes for details.")

    return redirect('sales_order_detail', pk=order.pk)


@role_required('sales', 'manager', 'admin', 'accountant')
def sales_order_invoice(request, pk):
    order = get_object_or_404(SalesOrder, pk=pk)
    items = order.items.select_related('item').all()
    return render(request, 'sales/sales_order_invoice.html', {'order': order, 'items': items})


@role_required('sales', 'manager', 'admin', 'accountant')
def sales_order_invoice_pdf(request, pk):
    order = get_object_or_404(SalesOrder, pk=pk)
    items = order.items.select_related('item').all()
    context = {
        'order': order,
        'items': items,
        'logo_data_uri': get_logo_data_uri(),
    }
    return render_to_pdf('sales/sales_order_invoice_pdf.html', context, f'{order.order_number}_invoice.pdf')


@role_required('sales')
def customer_list(request):
    customers = Customer.objects.order_by('name')
    paginator = Paginator(customers, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'sales/customer_list.html', {'page_obj': page_obj})


@role_required('sales')
def customer_create(request):
    if request.method == 'POST':
        form = CustomerForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Customer added successfully.")
            return redirect('customer_list')
    else:
        form = CustomerForm()
    return render(request, 'sales/customer_form.html', {'form': form})

@role_required('sales')
def customer_edit(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, f"Customer {customer.name} updated successfully.")
            return redirect('customer_list')
    else:
        form = CustomerForm(instance=customer)
    return render(request, 'sales/customer_form.html', {'form': form, 'editing': True, 'customer': customer})


@role_required('sales')
def customer_toggle_active(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        customer.is_active = not customer.is_active
        customer.save()
        status = "activated" if customer.is_active else "deactivated"
        messages.success(request, f"Customer {customer.name} has been {status}.")
    return redirect('customer_list')