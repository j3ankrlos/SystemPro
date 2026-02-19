from django.urls import path
from . import views

urlpatterns = [
    path('', views.EmployeeListView.as_view(), name='employee_list'),
    path('new/', views.EmployeeCreateView.as_view(), name='employee_create'),
    path('<int:pk>/', views.EmployeeDetailView.as_view(), name='employee_detail'),
    path('<int:pk>/edit/', views.EmployeeUpdateView.as_view(), name='employee_update'),
    path('bulk-import/', views.bulk_import_personnel, name='employee_bulk_import'),
    
    # AJAX for locations
    path('ajax/load-municipalities/', views.load_municipalities, name='ajax_load_municipalities'),
    path('ajax/load-parishes/', views.load_parishes, name='ajax_load_parishes'),
]
