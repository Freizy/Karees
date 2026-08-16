from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from .models import GoodsReceipt, Supplier
from .forms import GoodsReceiptForm, SupplierForm
from accounts.decorators import role_required


@login_required
def goods_receipt_list(request):
    receipts = GoodsReceipt.objects.select_related('supplier', 'item').order_by('-date_received')
    paginator = Paginator(receipts, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'procurement/goods_receipt_list.html', {'page_obj': page_obj})


@login_required
def goods_receipt_create(request):
    if request.method == 'POST':
        form = GoodsReceiptForm(request.POST)
        if form.is_valid():
            receipt = form.save(commit=False)
            receipt.recorded_by = request.user
            receipt.save()
            messages.success(request, f"Goods Receipt {receipt.receipt_number} recorded successfully. Awaiting quality check before stock is updated.")
            return redirect('goods_receipt_list')
    else:
        form = GoodsReceiptForm()
    return render(request, 'procurement/goods_receipt_form.html', {'form': form})


@login_required
def goods_receipt_detail(request, pk):
    receipt = get_object_or_404(GoodsReceipt, pk=pk)
    return render(request, 'procurement/goods_receipt_detail.html', {'receipt': receipt})

@role_required('warehouse')
def supplier_list(request):
    suppliers = Supplier.objects.order_by('name')
    paginator = Paginator(suppliers, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'procurement/supplier_list.html', {'page_obj': page_obj})


@role_required('warehouse')
def supplier_create(request):
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Supplier added successfully.")
            return redirect('supplier_list')
    else:
        form = SupplierForm()
    return render(request, 'procurement/supplier_form.html', {'form': form})

@role_required('warehouse')
def supplier_edit(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method == 'POST':
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            form.save()
            messages.success(request, f"Supplier {supplier.name} updated successfully.")
            return redirect('supplier_list')
    else:
        form = SupplierForm(instance=supplier)
    return render(request, 'procurement/supplier_form.html', {'form': form, 'editing': True, 'supplier': supplier})


@role_required('warehouse')
def supplier_toggle_active(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method == 'POST':
        supplier.is_active = not supplier.is_active
        supplier.save()
        status = "activated" if supplier.is_active else "deactivated"
        messages.success(request, f"Supplier {supplier.name} has been {status}.")
    return redirect('supplier_list')