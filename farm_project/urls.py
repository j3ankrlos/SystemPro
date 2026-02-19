from django.contrib import admin
from django.urls import path, include, reverse_lazy
from core.views import dashboard
from core import notification_views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', dashboard, name='dashboard'),
    path('login/', auth_views.LoginView.as_view(template_name='authentication/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    path('password-change/', auth_views.PasswordChangeView.as_view(
        template_name='authentication/password_change.html',
        success_url=reverse_lazy('password_change_done')
    ), name='password_change'),
    path('password-change/done/', auth_views.PasswordChangeDoneView.as_view(
        template_name='authentication/password_change_done.html'
    ), name='password_change_done'),
    
    # Notifications API
    path('api/notifications/', notification_views.get_notifications, name='api_notifications'),
    path('api/notifications/<int:notification_id>/read/', notification_views.mark_notification_read, name='api_notification_read'),
    path('api/notifications/mark-all-read/', notification_views.mark_all_read, name='api_notifications_mark_all_read'),
    
    # App URLs
    path('auth/', include('authentication.urls')),
    path('inventory/', include('inventory.urls')),
    path('certificates/', include('certificates.urls')),
    path('personnel/', include('personnel.urls')),
    path('reports/', include('reports.urls')),
]

from django.conf import settings
from django.conf.urls.static import static

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
