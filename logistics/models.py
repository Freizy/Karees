from django.db import models, transaction, IntegrityError
from django.db.models.deletion import CASCADE
from django.contrib.auth.models import User
from sales.models import Customer


class Container(models.Model):
    SIZE_CHOICES = [
        ('20ft', '20ft Standard'),
        ('40ft', '40ft Standard'),
        ('40ft_hc', '40ft High Cube'),
        ('45ft', '45ft'),
    ]
    TYPE_CHOICES = [
        ('dry', 'Dry Container'),
        ('reefer', 'Reefer (Refrigerated)'),
        ('tank', 'Tank Container'),
        ('flat_rack', 'Flat Rack'),
        ('open_top', 'Open Top'),
    ]
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('in_transit', 'In Transit'),
        ('at_destination', 'At Destination'),
        ('maintenance', 'Under Maintenance'),
    ]

    container_number = models.CharField(max_length=20, unique=True)
    seal_number = models.CharField(max_length=50, blank=True)
    container_size = models.CharField(max_length=10, choices=SIZE_CHOICES)
    container_type = models.CharField(max_length=15, choices=TYPE_CHOICES, default='dry')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='available')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['container_number']

    def __str__(self):
        return f"{self.container_number} ({self.get_container_size_display()})"


class Truck(models.Model):
    TYPE_CHOICES = [
        ('rigid', 'Rigid Truck'),
        ('tractor_head', 'Tractor Head'),
        ('flatbed', 'Flatbed'),
    ]
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('in_transit', 'In Transit'),
        ('maintenance', 'Under Maintenance'),
        ('retired', 'Retired'),
    ]

    registration_number = models.CharField(max_length=20, unique=True)
    truck_type = models.CharField(max_length=15, choices=TYPE_CHOICES, default='tractor_head')
    capacity_tons = models.DecimalField(max_digits=5, decimal_places=2)
    plate_number = models.CharField(max_length=20, unique=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='available')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['registration_number']

    def __str__(self):
        return f"{self.registration_number} ({self.get_truck_type_display()})"


class Driver(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='driver_profile')
    license_number = models.CharField(max_length=50)
    license_expiry = models.DateField()
    phone = models.CharField(max_length=20)
    emergency_contact = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.license_number})"


class Route(models.Model):
    name = models.CharField(max_length=200)
    origin = models.CharField(max_length=200)
    destination = models.CharField(max_length=200)
    distance_km = models.DecimalField(max_digits=7, decimal_places=1, null=True, blank=True)
    estimated_hours = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Dispatch(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('loaded', 'Loaded'),
        ('in_transit', 'In Transit'),
        ('at_destination', 'At Destination'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]
    PAYMENT_STATUS_CHOICES = [
        ('unpaid', 'Unpaid'),
        ('partially_paid', 'Partially Paid'),
        ('paid', 'Paid'),
    ]
    PORT_CHOICES = [
        ('tema', 'Tema Port'),
        ('takoradi', 'Takoradi Port'),
        ('other', 'Other'),
    ]

    dispatch_number = models.CharField(max_length=50, unique=True, blank=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='logistics_dispatches')
    truck = models.ForeignKey(Truck, on_delete=models.PROTECT, related_name='dispatches')
    driver = models.ForeignKey(User, on_delete=models.PROTECT, related_name='driver_dispatches')
    route = models.ForeignKey(Route, on_delete=models.SET_NULL, null=True, blank=True, related_name='dispatches')
    port_of_loading = models.CharField(max_length=15, choices=PORT_CHOICES, default='tema')
    destination_address = models.CharField(max_length=300)
    dispatch_date = models.DateField()
    estimated_delivery = models.DateField(null=True, blank=True)
    actual_delivery_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    quoted_price = models.DecimalField(max_digits=12, decimal_places=2)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='unpaid')
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='dispatches_created')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-dispatch_date', '-created_at']

    def save(self, *args, **kwargs):
        if not self.dispatch_number:
            for _ in range(10):
                try:
                    with transaction.atomic():
                        last = Dispatch.objects.order_by('-id').select_for_update().first()
                        next_id = (last.id + 1) if last else 1
                        self.dispatch_number = f"DSP-{next_id:05d}"
                        super().save(*args, **kwargs)
                        return
                except IntegrityError:
                    continue
            raise ValueError("Could not generate a unique dispatch number after 10 attempts")
        super().save(*args, **kwargs)

    @property
    def total_expenses(self):
        return sum(e.amount for e in self.expenses.all())

    @property
    def balance_due(self):
        return self.quoted_price - self.amount_paid

    @property
    def profit(self):
        return self.quoted_price - self.total_expenses

    def __str__(self):
        return f"{self.dispatch_number} - {self.customer.name}"


class DispatchContainer(models.Model):
    dispatch = models.ForeignKey(Dispatch, on_delete=models.CASCADE, related_name='containers')
    container = models.ForeignKey(Container, on_delete=models.PROTECT, related_name='dispatches')
    seal_number = models.CharField(max_length=50, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        unique_together = ('dispatch', 'container')

    def __str__(self):
        return f"{self.dispatch.dispatch_number} - {self.container.container_number}"


class TripExpense(models.Model):
    EXPENSE_TYPE_CHOICES = [
        ('fuel', 'Fuel'),
        ('toll', 'Toll'),
        ('parking', 'Parking'),
        ('driver_advance', 'Driver Advance'),
        ('maintenance', 'Maintenance'),
        ('per_diem', 'Per Diem'),
        ('other', 'Other'),
    ]

    dispatch = models.ForeignKey(Dispatch, on_delete=models.CASCADE, related_name='expenses')
    expense_type = models.CharField(max_length=20, choices=EXPENSE_TYPE_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.CharField(max_length=255, blank=True)
    receipt_photo = models.ImageField(upload_to='logistics/receipts/', null=True, blank=True)
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.dispatch.dispatch_number} - {self.get_expense_type_display()} - GHS {self.amount}"


class ProofOfDelivery(models.Model):
    ID_TYPE_CHOICES = [
        ('national_id', 'National ID'),
        ('passport', 'Passport'),
        ('driver_license', 'Driver License'),
        ('other', 'Other'),
    ]

    dispatch = models.OneToOneField(Dispatch, on_delete=CASCADE, related_name='pod')
    delivered_to = models.CharField(max_length=200)
    receiver_phone = models.CharField(max_length=20, blank=True)
    receiver_id_type = models.CharField(max_length=15, choices=ID_TYPE_CHOICES, default='national_id')
    receiver_id_number = models.CharField(max_length=50, blank=True)
    delivery_date = models.DateField()
    delivery_time = models.TimeField()
    delivery_notes = models.TextField(blank=True)
    photo = models.ImageField(upload_to='logistics/pod/', null=True, blank=True)
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"POD - {self.dispatch.dispatch_number} delivered to {self.delivered_to}"


class ContainerMovement(models.Model):
    STATUS_CHOICES = [
        ('at_port', 'At Port'),
        ('loaded', 'Loaded on Truck'),
        ('in_transit', 'In Transit'),
        ('at_destination', 'At Destination'),
        ('unloaded', 'Unloaded'),
    ]

    dispatch = models.ForeignKey(Dispatch, on_delete=CASCADE, related_name='movements')
    container = models.ForeignKey(Container, on_delete=CASCADE, related_name='movements')
    location = models.CharField(max_length=200)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES)
    timestamp = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.container.container_number} - {self.get_status_display()} at {self.location}"
