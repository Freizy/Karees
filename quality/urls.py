from django.urls import path
from . import views

urlpatterns = [
    path('queue/', views.quality_check_queue, name='quality_check_queue'),
    path('goods-receipt/<int:receipt_id>/check/', views.goods_receipt_quality_check_create, name='goods_receipt_quality_check_create'),
    path('production-batch/<int:batch_id>/check/', views.production_batch_quality_check_create, name='production_batch_quality_check_create'),
]