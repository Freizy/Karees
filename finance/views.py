from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import SupplierPayment, CustomerPayment, Expense
from .forms import SupplierPaymentForm, CustomerPaymentForm, ExpenseForm
from accounts.decorators import role_required

@login_required
def payment_list(request):
    supplier_payments = SupplierPayment.objects.select_related('supplier', 'goods_receipt').order_by('-payment_date')
    customer_payments = CustomerPayment.objects.select_related('customer', 'sales_order').order_by('-payment_date')
    return render(request, 'finance/payment_list.html', {
        'supplier_payments': supplier_payments,
        'customer_payments': customer_payments,
    })


@login_required
def supplier_payment_create(request):
    if request.method == 'POST':
        form = SupplierPaymentForm(request.POST)
        if form.is_valid():
            payment = form.save(commit=False)
            payment.recorded_by = request.user
            payment.save()
            messages.success(request, f"Payment {payment.payment_number} recorded for {payment.supplier.name}.")
            return redirect('payment_list')
    else:
        form = SupplierPaymentForm()
    return render(request, 'finance/supplier_payment_form.html', {'form': form})


@login_required
def customer_payment_create(request):
    if request.method == 'POST':
        form = CustomerPaymentForm(request.POST)
        if form.is_valid():
            payment = form.save(commit=False)
            payment.recorded_by = request.user
            payment.save()
            messages.success(request, f"Payment {payment.payment_number} recorded for {payment.customer.name}.")
            return redirect('payment_list')
    else:
        form = CustomerPaymentForm()
    return render(request, 'finance/customer_payment_form.html', {'form': form})


@login_required
def supplier_payment_detail(request, pk):
    payment = get_object_or_404(SupplierPayment, pk=pk)
    return render(request, 'finance/supplier_payment_detail.html', {'payment': payment})


@login_required
def customer_payment_detail(request, pk):
    payment = get_object_or_404(CustomerPayment, pk=pk)
    return render(request, 'finance/customer_payment_detail.html', {'payment': payment})



@role_required('accountant')
def expense_list(request):
    expenses = Expense.objects.order_by('-expense_date')
    return render(request, 'finance/expense_list.html', {'expenses': expenses})


@role_required('accountant')
def expense_create(request):
    if request.method == 'POST':
        form = ExpenseForm(request.POST)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.recorded_by = request.user
            expense.save()
            messages.success(request, f"Expense {expense.expense_number} recorded successfully.")
            return redirect('expense_list')
    else:
        form = ExpenseForm()
    return render(request, 'finance/expense_form.html', {'form': form})