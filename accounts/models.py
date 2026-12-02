from django.db import models
from django.contrib.auth.models import User


class UserRole(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Administrator'),
        ('manager', 'Manager'),
        ('warehouse', 'Warehouse Staff'),
        ('production', 'Production Supervisor'),
        ('lab', 'Lab Technician'),
        ('sales', 'Sales Staff'),
        ('accountant', 'Accountant'),
        ('logistics', 'Logistics Staff'),
        ('driver', 'Driver'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='userroles')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)

    class Meta:
        unique_together = ('user', 'role')

    def __str__(self):
        return f"{self.user.username} → {self.get_role_display()}"


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    is_active_staff = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # HR fields
    department = models.ForeignKey('hr.Department', on_delete=models.SET_NULL, null=True, blank=True, related_name='employees')
    position = models.CharField(max_length=100, blank=True)
    hire_date = models.DateField(null=True, blank=True)
    salary = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.CharField(max_length=255, blank=True)
    emergency_contact = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.user.username} - {self.department or 'No department'}"

    def get_roles(self):
        if self.user.is_superuser:
            return {r for r, _ in UserRole.ROLE_CHOICES}
        return set(self.user.userroles.values_list('role', flat=True))

    def has_role(self, *role_names):
        if self.user.is_superuser:
            return True
        return self.user.userroles.filter(role__in=role_names).exists()
