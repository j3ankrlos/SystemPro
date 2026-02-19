from django.urls import path
from . import views

urlpatterns = [
    path('', views.report_dashboard, name='report_dashboard'),
    path('inventory/excel/', views.export_inventory_excel, name='report_inventory_excel'),
]
