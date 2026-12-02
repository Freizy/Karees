from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/', auth_views.LoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    path('', include('dashboard.urls')),
    path('procurement/', include('procurement.urls')),
    path('production/', include('production.urls')),
    path('sales/', include('sales.urls')),
    path('finance/', include('finance.urls')),
    path('quality/', include('quality.urls')),
    path('reports/', include('reports.urls')),
    path('hr/', include('hr.urls')),
    path('logistics/', include('logistics.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)