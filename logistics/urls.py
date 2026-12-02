from django.urls import path
from . import views

urlpatterns = [
    path('', views.logistics_dashboard, name='logistics_dashboard'),

    # Containers
    path('containers/', views.container_list, name='container_list'),
    path('containers/new/', views.container_create, name='container_create'),
    path('containers/<int:pk>/', views.container_detail, name='container_detail'),
    path('containers/<int:pk>/edit/', views.container_edit, name='container_edit'),

    # Fleet
    path('fleet/', views.truck_list, name='truck_list'),
    path('fleet/new/', views.truck_create, name='truck_create'),
    path('fleet/<int:pk>/', views.truck_detail, name='truck_detail'),
    path('fleet/<int:pk>/edit/', views.truck_edit, name='truck_edit'),

    # Drivers
    path('drivers/', views.driver_list, name='driver_list'),
    path('drivers/new/', views.driver_create, name='driver_create'),
    path('drivers/<int:pk>/edit/', views.driver_edit, name='driver_edit'),

    # Routes
    path('routes/', views.route_list, name='route_list'),
    path('routes/new/', views.route_create, name='route_create'),
    path('routes/<int:pk>/edit/', views.route_edit, name='route_edit'),

    # Dispatches
    path('dispatches/', views.dispatch_list, name='dispatch_list'),
    path('dispatches/new/', views.dispatch_create, name='dispatch_create'),
    path('dispatches/<int:pk>/', views.dispatch_detail, name='dispatch_detail'),
    path('dispatches/<int:pk>/edit/', views.dispatch_edit, name='dispatch_edit'),
    path('dispatches/<int:pk>/status/', views.dispatch_update_status, name='dispatch_update_status'),
    path('dispatches/<int:pk>/waybill/', views.dispatch_waybill, name='dispatch_waybill'),

    # Trip Expenses
    path('dispatches/<int:dispatch_pk>/expenses/', views.trip_expense_list, name='trip_expense_list'),
    path('dispatches/<int:dispatch_pk>/expenses/add/', views.trip_expense_create, name='trip_expense_create'),

    # POD
    path('dispatches/<int:dispatch_pk>/pod/', views.pod_create, name='pod_create'),
]
