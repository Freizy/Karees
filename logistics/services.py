from django.db import transaction
from django.utils import timezone
from .models import Dispatch, DispatchContainer, Container, ContainerMovement


VALID_STATUS_TRANSITIONS = {
    'pending': ['loaded', 'cancelled'],
    'loaded': ['in_transit', 'cancelled'],
    'in_transit': ['at_destination', 'cancelled'],
    'at_destination': ['delivered', 'cancelled'],
    'delivered': [],
    'cancelled': [],
}


def update_dispatch_status(dispatch, new_status, user, notes=''):
    if new_status not in VALID_STATUS_TRANSITIONS.get(dispatch.status, []):
        raise ValueError(
            f"Cannot transition from '{dispatch.get_status_display()}' to "
            f"'{dict(Dispatch.STATUS_CHOICES).get(new_status, new_status)}'"
        )

    with transaction.atomic():
        dispatch.status = new_status

        if new_status == 'loaded':
            dispatch.containers.select_related('container').all()
            for dc in dispatch.containers.all():
                container = dc.container
                container.status = 'in_transit'
                container.save()
                ContainerMovement.objects.create(
                    dispatch=dispatch,
                    container=container,
                    location=dispatch.port_of_loading,
                    status='loaded',
                    notes=notes or f"Loaded at {dispatch.get_port_of_loading_display()}",
                    recorded_by=user,
                )

        elif new_status == 'in_transit':
            for dc in dispatch.containers.select_related('container').all():
                ContainerMovement.objects.create(
                    dispatch=dispatch,
                    container=dc.container,
                    location='In Transit',
                    status='in_transit',
                    notes=notes or 'Departed for destination',
                    recorded_by=user,
                )

        elif new_status == 'at_destination':
            for dc in dispatch.containers.select_related('container').all():
                ContainerMovement.objects.create(
                    dispatch=dispatch,
                    container=dc.container,
                    location=dispatch.destination_address,
                    status='at_destination',
                    notes=notes or 'Arrived at destination',
                    recorded_by=user,
                )

        elif new_status == 'delivered':
            dispatch.actual_delivery_date = timezone.now().date()
            for dc in dispatch.containers.select_related('container').all():
                container = dc.container
                container.status = 'available'
                container.save()
                ContainerMovement.objects.create(
                    dispatch=dispatch,
                    container=container,
                    location=dispatch.destination_address,
                    status='unloaded',
                    notes=notes or 'Delivered and unloaded',
                    recorded_by=user,
                )

        elif new_status == 'cancelled':
            for dc in dispatch.containers.select_related('container').all():
                container = dc.container
                if container.status == 'in_transit':
                    container.status = 'available'
                    container.save()
                    ContainerMovement.objects.create(
                        dispatch=dispatch,
                        container=container,
                        location='Cancelled',
                        status='unloaded',
                        notes=notes or 'Dispatch cancelled — container released',
                        recorded_by=user,
                    )

        dispatch.save()
    return dispatch
