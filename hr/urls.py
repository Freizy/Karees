from django.urls import path
from . import views

urlpatterns = [
    path('', views.hr_dashboard, name='hr_dashboard'),

    path('employees/', views.employee_list, name='hr_employee_list'),
    path('employees/<int:pk>/edit/', views.employee_edit, name='hr_employee_edit'),
    path('employees/<int:pk>/toggle/', views.employee_toggle_active, name='hr_employee_toggle_active'),

    path('departments/', views.department_list, name='hr_department_list'),
    path('departments/add/', views.department_create, name='hr_department_create'),
    path('departments/<int:pk>/edit/', views.department_edit, name='hr_department_edit'),
    path('departments/<int:pk>/toggle/', views.department_toggle_active, name='hr_department_toggle_active'),

    path('attendance/', views.attendance_list, name='hr_attendance_list'),
    path('attendance/<int:pk>/edit/', views.attendance_edit, name='hr_attendance_edit'),
    path('attendance/sign-in/', views.attendance_sign_in, name='attendance_sign_in'),
    path('attendance/sign-out/', views.attendance_sign_out, name='attendance_sign_out'),

    path('leave/', views.leave_request_list, name='hr_leave_request_list'),
    path('leave/add/', views.leave_request_create, name='hr_leave_request_create'),
    path('leave/<int:pk>/approve/', views.leave_request_approve, name='hr_leave_request_approve'),
    path('leave/<int:pk>/reject/', views.leave_request_reject, name='hr_leave_request_reject'),

    path('payroll/', views.payroll_list, name='hr_payroll_list'),
    path('payroll/add/', views.payroll_create, name='hr_payroll_create'),
    path('payroll/<int:pk>/mark-paid/', views.payroll_mark_paid, name='hr_payroll_mark_paid'),
]