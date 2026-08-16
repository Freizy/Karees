from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import QualityCheck
from .forms import GoodsReceiptQualityCheckForm, ProductionBatchQualityCheckForm
from procurement.models import GoodsReceipt
from production.models import ProductionBatch
from accounts.decorators import role_required


@role_required('lab')
def quality_check_queue(request):
    pending_receipts = GoodsReceipt.objects.filter(
        quality_status='pending'
    ).select_related('supplier', 'item')

    pending_batches = ProductionBatch.objects.filter(
        status='in_progress'
    ).select_related('finished_product')

    return render(request, 'quality/quality_check_queue.html', {
        'pending_receipts': pending_receipts,
        'pending_batches': pending_batches,
    })


@role_required('lab')
def goods_receipt_quality_check_create(request, receipt_id):
    receipt = get_object_or_404(GoodsReceipt, pk=receipt_id)

    if hasattr(receipt, 'quality_check'):
        messages.warning(request, f"A quality check already exists for {receipt.receipt_number}.")
        return redirect('goods_receipt_detail', pk=receipt.pk)

    # Pre-build an instance with the relationship already attached
    instance = QualityCheck(
        check_type='raw_material_incoming',
        related_receipt=receipt,
        item=receipt.item,
    )

    if request.method == 'POST':
        form = GoodsReceiptQualityCheckForm(request.POST, instance=instance)
        if form.is_valid():
            check = form.save(commit=False)
            check.checked_by = request.user
            check.save()
            messages.success(request, f"Quality check recorded for {receipt.receipt_number}. Result: {check.get_result_display()}.")
            return redirect('goods_receipt_detail', pk=receipt.pk)
    else:
        form = GoodsReceiptQualityCheckForm(instance=instance)

    return render(request, 'quality/goods_receipt_quality_check_form.html', {
        'form': form,
        'receipt': receipt,
    })


@role_required('lab')
def production_batch_quality_check_create(request, batch_id):
    batch = get_object_or_404(ProductionBatch, pk=batch_id)

    if hasattr(batch, 'quality_check'):
        messages.warning(request, f"A quality check already exists for {batch.batch_number}.")
        return redirect('production_batch_detail', pk=batch.pk)

    instance = QualityCheck(
        check_type='finished_goods',
        related_batch=batch,
        item=batch.finished_product,
    )

    if request.method == 'POST':
        form = ProductionBatchQualityCheckForm(request.POST, instance=instance)
        if form.is_valid():
            check = form.save(commit=False)
            check.checked_by = request.user
            check.save()
            messages.success(request, f"Quality check recorded for {batch.batch_number}. Result: {check.get_result_display()}.")
            return redirect('production_batch_detail', pk=batch.pk)
    else:
        form = ProductionBatchQualityCheckForm(instance=instance)

    return render(request, 'quality/production_batch_quality_check_form.html', {
        'form': form,
        'batch': batch,
    })