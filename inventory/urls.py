from django.urls import path
from . import views

urlpatterns = [
    path('a002/', views.InventoryA002ListView.as_view(), name='inventory_a002_list'),
    path('a002/update-stock/', views.update_stock_a002, name='inventory_a002_update_stock'),
    path('a002/export/', views.export_inventory_a002_excel, name='inventory_a002_export'),
    
    path('a006/', views.InventoryA006ListView.as_view(), name='inventory_a006_list'),
    path('a006/update-stock/', views.update_stock_a006, name='inventory_a006_update_stock'),
    path('a006/export/', views.export_inventory_a006_excel, name='inventory_a006_export'),
    
    path('requests/', views.TransferRequestListView.as_view(), name='transfer_request_list'),
    path('requests/new/', views.TransferRequestCreateView.as_view(), name='transfer_request_create'),
    path('requests/<int:pk>/review/', views.review_request, name='transfer_request_review'),
    path('requests/<int:pk>/approve/', views.approve_request, name='transfer_request_approve'),
    path('requests/<int:pk>/reject/', views.reject_request, name='transfer_request_reject'),
    path('requests/<int:pk>/print/', views.print_request, name='transfer_request_print'),
    path('requests/<int:pk>/excel/', views.export_transfer_request_excel, name='transfer_request_excel'),
    path('requests/<int:pk>/pdf/', views.export_transfer_request_pdf, name='transfer_request_pdf'),
    
    # Entradas de Almacén (A002)
    path('entries/', views.StockEntryListView.as_view(), name='stock_entry_list'),
    path('entries/new-manual/', views.StockEntryCreateView.as_view(), name='stock_entry_create_manual'),
    path('entries/new-bulk/', views.StockEntryBulkUploadView.as_view(), name='stock_entry_bulk_upload'),
    
    # API
    path('api/product/<int:product_id>/', views.get_product_details, name='api_product_details'),

    # Consumos (A006)
    path('consumption/', views.ConsumptionListView.as_view(), name='consumption_list'),
    path('consumption/new/', views.ConsumptionCreateView.as_view(), name='consumption_create'),
    path('consumption/<int:pk>/edit/', views.ConsumptionUpdateView.as_view(), name='consumption_edit'),
    path('consumption/<int:pk>/close/', views.consumption_close, name='consumption_close'),
    path('consumption/<int:pk>/export/', views.ConsumptionExportPDFView.as_view(), name='consumption_export'),
]
