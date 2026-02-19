from django.shortcuts import render
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.conf import settings
from pathlib import Path
import openpyxl
from inventory.models import InventoryA002, InventoryA006

@login_required
def export_inventory_excel(request):
    """
    Exports inventory report using 'PlanillaConsumo.xlsx' for A006 data.
    """
    template_path = Path(settings.MEDIA_ROOT) / 'templates' / 'excel' / 'PlanillaConsumo.xlsx'
    
    if template_path.exists():
        wb = openpyxl.load_workbook(template_path)
        ws = wb.active
        # Mapeo según análisis de PlanillaConsumo.xlsx
        # Empezamos en la fila 8 según el análisis anterior
        start_row = 8
        for idx, item in enumerate(InventoryA006.objects.select_related('product').all(), start=start_row):
            ws.cell(row=idx, column=2, value=idx-start_row+1) # N°
            ws.cell(row=idx, column=3, value=item.product.code)
            ws.cell(row=idx, column=4, value=item.product.name)
            ws.cell(row=idx, column=9, value=item.product.unit_measure)
            ws.cell(row=idx, column=11, value=item.stock)
        
        filename = "Reporte_Consumo_Actual.xlsx"
    else:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Inventario A006"
        ws.append(["Código", "Producto", "Stock"])
        for item in InventoryA006.objects.all():
            ws.append([item.product.code, item.product.name, item.stock])
        filename = "Reporte_Inventario.xlsx"

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response

@login_required
def report_dashboard(request):
    return render(request, 'reports/report_dashboard.html')
