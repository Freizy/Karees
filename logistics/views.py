from datetime import date

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Sum, Count, F, DecimalField, Q
from django.db.models.functions import Coalesce
from django.http import Http404

from accounts.decorators import role_required
from accounts.models import UserRole
from .models import (
    Container, Truck, Driver, Route, Dispatch,
    DispatchContainer, TripExpense, ProofOfDelivery, ContainerMovement
)
from .forms import (
    ContainerForm, TruckForm, DriverForm, RouteForm,
    DispatchForm, DispatchContainerFormSet, TripExpenseForm, PODForm
)
from .services import update_dispatch_status


# ---------- DASHBOARD ----------

@role_required('admin', 'manager', 'logistics')
def logistics_dashboard(request):
    today = date.today()

    active_dispatches = Dispatch.objects.exclude(status__in=['delivered', 'cancelled']).count()
    in_transit = Dispatch.objects.filter(status='in_transit').count()
    delivered_this_month = Dispatch.objects.filter(
        status='delivered',
        actual_delivery_date__month=today.month,
        actual_delivery_date__year=today.year,
    ).count()

    monthly_revenue = Dispatch.objects.filter(
        dispatch_date__month=today.month,
        dispatch_date__year=today.year,
    ).aggregate(total=Coalesce(Sum('amount_paid'), 0, output_field=DecimalField()))['total']

    total_containers = Container.objects.count()
    containers_in_transit = Container.objects.filter(status='in_transit').count()
    trucks_total = Truck.objects.count()
    trucks_in_use = Truck.objects.filter(status='in_transit').count()

    recent_dispatches = Dispatch.objects.select_related('customer', 'truck', 'driver').order_by('-created_at')[:5]

    dispatch_status_counts = (
        Dispatch.objects.exclude(status__in=['delivered', 'cancelled'])
        .values('status')
        .annotate(count=Count('id'))
    )
    status_map = {d['status']: d['count'] for d in dispatch_status_counts}
    status_labels = ['Pending', 'Loaded', 'In Transit', 'At Destination']
    status_values = [status_map.get('pending', 0), status_map.get('loaded', 0),
                     status_map.get('in_transit', 0), status_map.get('at_destination', 0)]

    context = {
        'active_dispatches': active_dispatches,
        'in_transit': in_transit,
        'delivered_this_month': delivered_this_month,
        'monthly_revenue': monthly_revenue,
        'total_containers': total_containers,
        'containers_in_transit': containers_in_transit,
        'trucks_total': trucks_total,
        'trucks_in_use': trucks_in_use,
        'recent_dispatches': recent_dispatches,
        'status_labels': status_labels,
        'status_values': status_values,
    }
    return render(request, 'logistics/logistics_dashboard.html', context)


# ---------- CONTAINERS ----------

@role_required('admin', 'manager', 'logistics')
def container_list(request):
    status_filter = request.GET.get('status', '')
    containers = Container.objects.all()
    if status_filter:
        containers = containers.filter(status=status_filter)
    paginator = Paginator(containers, 25)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'logistics/container_list.html', {
        'page_obj': page_obj, 'status_filter': status_filter
    })


@role_required('admin', 'manager', 'logistics')
def container_create(request):
    if request.method == 'POST':
        form = ContainerForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Container created successfully.")
            return redirect('container_list')
    else:
        form = ContainerForm()
    return render(request, 'logistics/container_form.html', {'form': form})


@role_required('admin', 'manager', 'logistics')
def container_detail(request, pk):
    container = get_object_or_404(Container, pk=pk)
    movements = container.movements.select_related('dispatch', 'recorded_by').order_by('-timestamp')[:20]
    return render(request, 'logistics/container_detail.html', {
        'container': container, 'movements': movements
    })


@role_required('admin', 'manager', 'logistics')
def container_edit(request, pk):
    container = get_object_or_404(Container, pk=pk)
    if request.method == 'POST':
        form = ContainerForm(request.POST, instance=container)
        if form.is_valid():
            form.save()
            messages.success(request, "Container updated successfully.")
            return redirect('container_detail', pk=pk)
    else:
        form = ContainerForm(instance=container)
    return render(request, 'logistics/container_form.html', {'form': form, 'editing': True})


# ---------- TRUCKS / FLEET ----------

@role_required('admin', 'manager', 'logistics')
def truck_list(request):
    status_filter = request.GET.get('status', '')
    trucks = Truck.objects.all()
    if status_filter:
        trucks = trucks.filter(status=status_filter)
    paginator = Paginator(trucks, 25)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'logistics/truck_list.html', {
        'page_obj': page_obj, 'status_filter': status_filter
    })


@role_required('admin', 'manager', 'logistics')
def truck_create(request):
    if request.method == 'POST':
        form = TruckForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Truck added successfully.")
            return redirect('truck_list')
    else:
        form = TruckForm()
    return render(request, 'logistics/truck_form.html', {'form': form})


@role_required('admin', 'manager', 'logistics')
def truck_detail(request, pk):
    truck = get_object_or_404(Truck, pk=pk)
    recent_dispatches = truck.dispatches.select_related('customer', 'driver').order_by('-dispatch_date')[:10]
    return render(request, 'logistics/truck_detail.html', {
        'truck': truck, 'recent_dispatches': recent_dispatches
    })


@role_required('admin', 'manager', 'logistics')
def truck_edit(request, pk):
    truck = get_object_or_404(Truck, pk=pk)
    if request.method == 'POST':
        form = TruckForm(request.POST, instance=truck)
        if form.is_valid():
            form.save()
            messages.success(request, "Truck updated successfully.")
            return redirect('truck_detail', pk=pk)
    else:
        form = TruckForm(instance=truck)
    return render(request, 'logistics/truck_form.html', {'form': form, 'editing': True})


# ---------- DRIVERS ----------

@role_required('admin', 'manager', 'logistics')
def driver_list(request):
    drivers = Driver.objects.select_related('user').order_by('user__first_name', 'user__username')
    paginator = Paginator(drivers, 25)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'logistics/driver_list.html', {'page_obj': page_obj})


@role_required('admin', 'manager', 'logistics')
def driver_create(request):
    if request.method == 'POST':
        form = DriverForm(request.POST)
        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                password=form.cleaned_data.get('password') or User.objects.make_random_password(),
                first_name=form.cleaned_data.get('first_name', ''),
                last_name=form.cleaned_data.get('last_name', ''),
                email=form.cleaned_data.get('email', ''),
            )
            UserRole.objects.create(user=user, role='driver')
            driver = form.save(commit=False)
            driver.user = user
            driver.save()
            messages.success(request, f"Driver {user.username} created successfully.")
            return redirect('driver_list')
    else:
        form = DriverForm()
    return render(request, 'logistics/driver_form.html', {'form': form})


@role_required('admin', 'manager', 'logistics')
def driver_edit(request, pk):
    driver = get_object_or_404(Driver, pk=pk)
    if request.method == 'POST':
        form = DriverForm(request.POST, instance=driver, user_instance=driver.user)
        if form.is_valid():
            form.save()
            messages.success(request, f"Driver {driver.user.username} updated successfully.")
            return redirect('driver_list')
    else:
        form = DriverForm(instance=driver, user_instance=driver.user)
    return render(request, 'logistics/driver_form.html', {'form': form, 'editing': True})


# ---------- ROUTES ----------

@role_required('admin', 'manager', 'logistics')
def route_list(request):
    routes = Route.objects.all()
    return render(request, 'logistics/route_list.html', {'routes': routes})


@role_required('admin', 'manager', 'logistics')
def route_create(request):
    if request.method == 'POST':
        form = RouteForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Route created successfully.")
            return redirect('route_list')
    else:
        form = RouteForm()
    return render(request, 'logistics/route_form.html', {'form': form})


@role_required('admin', 'manager', 'logistics')
def route_edit(request, pk):
    route = get_object_or_404(Route, pk=pk)
    if request.method == 'POST':
        form = RouteForm(request.POST, instance=route)
        if form.is_valid():
            form.save()
            messages.success(request, "Route updated successfully.")
            return redirect('route_list')
    else:
        form = RouteForm(instance=route)
    return render(request, 'logistics/route_form.html', {'form': form, 'editing': True})


# ---------- DISPATCHES ----------

@role_required('admin', 'manager', 'logistics', 'driver')
def dispatch_list(request):
    user_roles = set(request.user.userroles.values_list('role', flat=True))
    status_filter = request.GET.get('status', '')
    dispatches = Dispatch.objects.select_related('customer', 'truck', 'driver')

    if 'driver' in user_roles and not request.user.is_superuser and 'admin' not in user_roles and 'logistics' not in user_roles:
        dispatches = dispatches.filter(driver=request.user)

    if status_filter:
        dispatches = dispatches.filter(status=status_filter)

    paginator = Paginator(dispatches, 25)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'logistics/dispatch_list.html', {
        'page_obj': page_obj, 'status_filter': status_filter
    })


@role_required('admin', 'manager', 'logistics')
def dispatch_create(request):
    if request.method == 'POST':
        form = DispatchForm(request.POST)
        formset = DispatchContainerFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            dispatch = form.save(commit=False)
            dispatch.created_by = request.user
            dispatch.save()
            formset.instance = dispatch
            formset.save()
            messages.success(request, f"Dispatch {dispatch.dispatch_number} created successfully.")
            return redirect('dispatch_detail', pk=dispatch.pk)
    else:
        form = DispatchForm()
        formset = DispatchContainerFormSet()
    return render(request, 'logistics/dispatch_form.html', {'form': form, 'formset': formset})


@role_required('admin', 'manager', 'logistics', 'driver')
def dispatch_detail(request, pk):
    dispatch = get_object_or_404(
        Dispatch.objects.select_related('customer', 'truck', 'driver', 'route'),
        pk=pk
    )
    containers = dispatch.containers.select_related('container').all()
    expenses = dispatch.expenses.select_related('recorded_by').all()
    movements = dispatch.movements.select_related('container', 'recorded_by').order_by('timestamp')
    pod = getattr(dispatch, 'pod', None)
    total_expenses = dispatch.total_expenses
    return render(request, 'logistics/dispatch_detail.html', {
        'dispatch': dispatch,
        'containers': containers,
        'expenses': expenses,
        'movements': movements,
        'pod': pod,
        'total_expenses': total_expenses,
    })


@role_required('admin', 'manager', 'logistics')
def dispatch_edit(request, pk):
    dispatch = get_object_or_404(Dispatch, pk=pk)
    if dispatch.status != 'pending':
        messages.error(request, "Only pending dispatches can be edited.")
        return redirect('dispatch_detail', pk=pk)
    if request.method == 'POST':
        form = DispatchForm(request.POST, instance=dispatch)
        formset = DispatchContainerFormSet(request.POST, instance=dispatch)
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            messages.success(request, f"Dispatch {dispatch.dispatch_number} updated.")
            return redirect('dispatch_detail', pk=pk)
    else:
        form = DispatchForm(instance=dispatch)
        formset = DispatchContainerFormSet(instance=dispatch)
    return render(request, 'logistics/dispatch_form.html', {
        'form': form, 'formset': formset, 'editing': True
    })


@role_required('admin', 'manager', 'logistics', 'driver')
def dispatch_update_status(request, pk):
    dispatch = get_object_or_404(Dispatch, pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        notes = request.POST.get('notes', '')
        try:
            update_dispatch_status(dispatch, new_status, request.user, notes)
            messages.success(request, f"Dispatch status updated to {dispatch.get_status_display()}.")
        except ValueError as e:
            messages.error(request, str(e))
    return redirect('dispatch_detail', pk=pk)


# ---------- TRIP EXPENSES ----------

@role_required('admin', 'manager', 'logistics', 'driver')
def trip_expense_list(request, dispatch_pk):
    dispatch = get_object_or_404(Dispatch, pk=dispatch_pk)
    expenses = dispatch.expenses.select_related('recorded_by').order_by('-created_at')
    total = expenses.aggregate(total=Coalesce(Sum('amount'), 0, output_field=DecimalField()))['total']
    return render(request, 'logistics/trip_expense_list.html', {
        'dispatch': dispatch, 'expenses': expenses, 'total': total
    })


@role_required('admin', 'manager', 'logistics', 'driver')
def trip_expense_create(request, dispatch_pk):
    dispatch = get_object_or_404(Dispatch, pk=dispatch_pk)
    if request.method == 'POST':
        form = TripExpenseForm(request.POST, request.FILES)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.dispatch = dispatch
            expense.recorded_by = request.user
            expense.save()
            messages.success(request, f"Expense recorded: {expense.get_expense_type_display()} - GHS {expense.amount}")
            return redirect('trip_expense_list', dispatch_pk=dispatch_pk)
    else:
        form = TripExpenseForm()
    return render(request, 'logistics/trip_expense_form.html', {'form': form, 'dispatch': dispatch})


# ---------- PROOF OF DELIVERY ----------

@role_required('admin', 'manager', 'logistics')
def pod_create(request, dispatch_pk):
    dispatch = get_object_or_404(Dispatch, pk=dispatch_pk)
    if hasattr(dispatch, 'pod'):
        messages.info(request, "POD already recorded for this dispatch.")
        return redirect('dispatch_detail', pk=dispatch_pk)
    if request.method == 'POST':
        form = PODForm(request.POST, request.FILES)
        if form.is_valid():
            pod = form.save(commit=False)
            pod.dispatch = dispatch
            pod.recorded_by = request.user
            pod.save()
            if dispatch.status != 'delivered':
                try:
                    update_dispatch_status(dispatch, 'delivered', request.user, 'POD recorded')
                except ValueError:
                    dispatch.status = 'delivered'
                    dispatch.actual_delivery_date = pod.delivery_date
                    dispatch.save()
            messages.success(request, "Proof of Delivery recorded successfully.")
            return redirect('dispatch_detail', pk=dispatch_pk)
    else:
        form = PODForm(initial={'delivery_date': date.today()})
    return render(request, 'logistics/pod_form.html', {'form': form, 'dispatch': dispatch})


# ---------- WAYBILL PDF ----------

@role_required('admin', 'manager', 'logistics')
def dispatch_waybill(request, pk):
    dispatch = get_object_or_404(
        Dispatch.objects.select_related('customer', 'truck', 'driver', 'route'),
        pk=pk
    )
    containers = dispatch.containers.select_related('container').all()
    from sales.views import get_logo_data_uri
    logo_data_uri = get_logo_data_uri()
    from reports.utils import render_to_pdf
    return render_to_pdf('logistics/dispatch_waybill.html', {
        'dispatch': dispatch,
        'containers': containers,
        'logo_data_uri': logo_data_uri,
    }, f"waybill_{dispatch.dispatch_number}.pdf")
