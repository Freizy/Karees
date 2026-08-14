from django.urls import path
from . import views

urlpatterns = [
    path('', views.reports_home, name='reports_home'),

    path('inventory/', views.inventory_report, name='inventory_report'),
    path('inventory/pdf/', views.inventory_report_pdf, name='inventory_report_pdf'),

    path('production/', views.production_report, name='production_report'),
    path('production/pdf/', views.production_report_pdf, name='production_report_pdf'),

    path('quality/', views.quality_report, name='quality_report'),
    path('quality/pdf/', views.quality_report_pdf, name='quality_report_pdf'),

    path('sales/', views.sales_report, name='sales_report'),
    path('sales/pdf/', views.sales_report_pdf, name='sales_report_pdf'),

    path('payables/', views.payables_report, name='payables_report'),
    path('payables/pdf/', views.payables_report_pdf, name='payables_report_pdf'),

    path('receivables/', views.receivables_report, name='receivables_report'),
    path('receivables/pdf/', views.receivables_report_pdf, name='receivables_report_pdf'),

    path('expenses/', views.expense_report, name='expense_report'),
    path('expenses/pdf/', views.expense_report_pdf, name='expense_report_pdf'),
]