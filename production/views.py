from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from .models import ProductionBatch
from .forms import ProductionBatchForm, ConsumptionFormSet

@login_required
def production_batch_list(request):
    batches = ProductionBatch.objects.select_related('finished_product', 'supervised_by').order_by('-date_produced')
    paginator = Paginator(batches, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'production/production_batch_list.html', {'page_obj': page_obj})


@login_required
def production_batch_create(request):
    if request.method == 'POST':
        form = ProductionBatchForm(request.POST)
        formset = ConsumptionFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            batch = form.save(commit=False)
            batch.supervised_by = request.user
            batch.save()

            formset.instance = batch
            formset.save()

            messages.success(request, f"Production Batch {batch.batch_number} created. Status: In Progress — approve after quality check to update stock.")
            return redirect('production_batch_list')
    else:
        form = ProductionBatchForm()
        formset = ConsumptionFormSet()

    return render(request, 'production/production_batch_form.html', {
        'form': form,
        'formset': formset,
    })


@login_required
def production_batch_detail(request, pk):
    batch = get_object_or_404(ProductionBatch, pk=pk)
    return render(request, 'production/production_batch_detail.html', {'batch': batch})