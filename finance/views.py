from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from .models import SupplierPayment, CustomerPayment, Expense
from .forms import SupplierPaymentForm, CustomerPaymentForm, ExpenseForm
from accounts.decorators import role_required

@role_required('accountant')
def payment_list(request):
    supplier_payments = SupplierPayment.objects.select_related('supplier', 'goods_receipt').order_by('-payment_date')
    customer_payments = CustomerPayment.objects.select_related('customer', 'sales_order').order_by('-payment_date')
    sp_paginator = Paginator(supplier_payments, 25)
    cp_paginator = Paginator(customer_payments, 25)
    sp_page = sp_paginator.get_page(request.GET.get('sp_page'))
    cp_page = cp_paginator.get_page(request.GET.get('cp_page'))
    return render(request, 'finance/payment_list.html', {
        'sp_page': sp_page,
        'cp_page': cp_page,
    })


@role_required('accountant')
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


@role_required('accountant')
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


@role_required('accountant')
def supplier_payment_detail(request, pk):
    payment = get_object_or_404(SupplierPayment, pk=pk)
    return render(request, 'finance/supplier_payment_detail.html', {'payment': payment})


@role_required('accountant')
def customer_payment_detail(request, pk):
    payment = get_object_or_404(CustomerPayment, pk=pk)
    return render(request, 'finance/customer_payment_detail.html', {'payment': payment})



@role_required('accountant')
def expense_list(request):
    expenses = Expense.objects.order_by('-expense_date')
    paginator = Paginator(expenses, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'finance/expense_list.html', {'page_obj': page_obj})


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