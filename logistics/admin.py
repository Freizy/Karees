from django.contrib import admin
from .models import (
    Container, Truck, Driver, Route, Dispatch,
    DispatchContainer, TripExpense, ProofOfDelivery, ContainerMovement
)


class DispatchContainerInline(admin.TabularInline):
    model = DispatchContainer
    extra = 1


class TripExpenseInline(admin.TabularInline):
    model = TripExpense
    extra = 0
    readonly_fields = ('recorded_by',)


@admin.register(Container)
class ContainerAdmin(admin.ModelAdmin):
    list_display = ('container_number', 'seal_number', 'container_size', 'container_type', 'status')
    list_filter = ('status', 'container_size', 'container_type')
    search_fields = ('container_number', 'seal_number')


@admin.register(Truck)
class TruckAdmin(admin.ModelAdmin):
    list_display = ('registration_number', 'truck_type', 'capacity_tons', 'status')
    list_filter = ('status', 'truck_type')
    search_fields = ('registration_number', 'plate_number')


@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ('user', 'license_number', 'license_expiry', 'phone', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('user__username', 'license_number', 'phone')


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ('name', 'origin', 'destination', 'distance_km', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name', 'origin', 'destination')


@admin.register(Dispatch)
class DispatchAdmin(admin.ModelAdmin):
    list_display = ('dispatch_number', 'customer', 'truck', 'driver', 'status', 'dispatch_date')
    list_filter = ('status', 'payment_status', 'port_of_loading')
    search_fields = ('dispatch_number', 'customer__name')
    inlines = [DispatchContainerInline, TripExpenseInline]


@admin.register(TripExpense)
class TripExpenseAdmin(admin.ModelAdmin):
    list_display = ('dispatch', 'expense_type', 'amount', 'recorded_by', 'created_at')
    list_filter = ('expense_type',)


@admin.register(ProofOfDelivery)
class ProofOfDeliveryAdmin(admin.ModelAdmin):
    list_display = ('dispatch', 'delivered_to', 'delivery_date', 'delivery_time')
    search_fields = ('dispatch__dispatch_number', 'delivered_to')


@admin.register(ContainerMovement)
class ContainerMovementAdmin(admin.ModelAdmin):
    list_display = ('container', 'dispatch', 'location', 'status', 'timestamp')
    list_filter = ('status',)
