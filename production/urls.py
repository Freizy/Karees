from django.urls import path
from . import views

urlpatterns = [
    path('batches/', views.production_batch_list, name='production_batch_list'),
    path('batches/new/', views.production_batch_create, name='production_batch_create'),
    path('batches/<int:pk>/', views.production_batch_detail, name='production_batch_detail'),
]