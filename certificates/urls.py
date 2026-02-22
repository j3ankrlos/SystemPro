from django.urls import path
from . import views

urlpatterns = [
    path('', views.DeathCertificateListView.as_view(), name='certificate_list'),
    path('new/', views.DeathCertificateCreateView.as_view(), name='certificate_create'),
    path('<int:pk>/', views.DeathCertificateDetailView.as_view(), name='certificate_detail'),
    path('<int:pk>/edit/', views.DeathCertificateUpdateView.as_view(), name='certificate_edit'),
    path('causes/', views.DeathCauseManageView.as_view(), name='cause_manage'),
    path('causes/create-partial/', views.DeathCauseCreatePartialView.as_view(), name='cause_create_partial'),
    path('causes/<int:pk>/edit/', views.DeathCauseUpdateView.as_view(), name='cause_edit'),
    path('causes/<int:pk>/delete/', views.DeathCauseDeleteView.as_view(), name='cause_delete'),
    path('ajax/get-sections/', views.get_sections_by_nave, name='ajax_get_sections'),
    path('<int:pk>/export/', views.export_certificate_pdf, name='certificate_export'),
    path('<int:pk>/void/', views.void_certificate, name='certificate_void'),
]
