from django import forms
from django.contrib.auth.models import User
from .models import (
    Container, Truck, Driver, Route, Dispatch,
    DispatchContainer, TripExpense, ProofOfDelivery
)
from sales.models import Customer


class ContainerForm(forms.ModelForm):
    class Meta:
        model = Container
        fields = ['container_number', 'seal_number', 'container_size', 'container_type', 'status', 'notes']


class TruckForm(forms.ModelForm):
    class Meta:
        model = Truck
        fields = ['registration_number', 'truck_type', 'capacity_tons', 'plate_number', 'status', 'notes']


class DriverForm(forms.ModelForm):
    username = forms.CharField(max_length=150)
    password = forms.CharField(widget=forms.PasswordInput, required=False, help_text="Leave blank to keep existing password.")
    first_name = forms.CharField(max_length=30, required=False)
    last_name = forms.CharField(max_length=30, required=False)
    email = forms.EmailField(required=False)

    class Meta:
        model = Driver
        fields = ['license_number', 'license_expiry', 'phone', 'emergency_contact', 'is_active']

    def __init__(self, *args, **kwargs):
        self.user_instance = kwargs.pop('user_instance', None)
        super().__init__(*args, **kwargs)
        if self.user_instance:
            self.fields['username'].initial = self.user_instance.username
            self.fields['first_name'].initial = self.user_instance.first_name
            self.fields['last_name'].initial = self.user_instance.last_name
            self.fields['email'].initial = self.user_instance.email
            self.fields['username'].widget.attrs['readonly'] = True

    def save(self, commit=True):
        driver = super().save(commit=False)
        if self.user_instance:
            self.user_instance.first_name = self.cleaned_data.get('first_name', '')
            self.user_instance.last_name = self.cleaned_data.get('last_name', '')
            self.user_instance.email = self.cleaned_data.get('email', '')
            if self.cleaned_data.get('password'):
                self.user_instance.set_password(self.cleaned_data['password'])
            self.user_instance.save()
        driver.user = self.user_instance
        if commit:
            driver.save()
        return driver


class RouteForm(forms.ModelForm):
    class Meta:
        model = Route
        fields = ['name', 'origin', 'destination', 'distance_km', 'estimated_hours', 'is_active']


class DispatchForm(forms.ModelForm):
    class Meta:
        model = Dispatch
        fields = [
            'customer', 'truck', 'driver', 'route', 'port_of_loading',
            'destination_address', 'dispatch_date', 'estimated_delivery',
            'quoted_price', 'notes'
        ]
        widgets = {
            'dispatch_date': forms.DateInput(attrs={'type': 'date'}),
            'estimated_delivery': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['customer'].queryset = Customer.objects.filter(is_active=True)
        self.fields['truck'].queryset = Truck.objects.filter(status='available')
        self.fields['driver'].queryset = User.objects.filter(
            userroles__role='driver', is_active=True
        ).distinct()
        self.fields['route'].queryset = Route.objects.filter(is_active=True)


class DispatchContainerForm(forms.ModelForm):
    class Meta:
        model = DispatchContainer
        fields = ['container', 'seal_number', 'notes']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['container'].queryset = Container.objects.filter(status='available')


DispatchContainerFormSet = forms.inlineformset_factory(
    Dispatch, DispatchContainer,
    form=DispatchContainerForm,
    extra=2,
    can_delete=True,
    min_num=1,
    validate_min=True,
)


class TripExpenseForm(forms.ModelForm):
    class Meta:
        model = TripExpense
        fields = ['expense_type', 'amount', 'description', 'receipt_photo']
        widgets = {
            'description': forms.TextInput(attrs={'placeholder': 'e.g. Fuel at Tema fuel station'}),
        }


class PODForm(forms.ModelForm):
    class Meta:
        model = ProofOfDelivery
        fields = [
            'delivered_to', 'receiver_phone', 'receiver_id_type', 'receiver_id_number',
            'delivery_date', 'delivery_time', 'delivery_notes', 'photo'
        ]
        widgets = {
            'delivery_date': forms.DateInput(attrs={'type': 'date'}),
            'delivery_time': forms.TimeInput(attrs={'type': 'time'}),
        }
