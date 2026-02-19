
import openpyxl
from django.conf import settings
import os
from datetime import datetime

def export_consumption_to_excel(consumption_record):
    """
    Fills the PlanillaConsumo.xlsx template with a ConsumptionRecord and its details.
    Preserves original formatting by avoiding style overrides.
    """
    template_path = os.path.join(settings.MEDIA_ROOT, 'templates', 'excel', 'PlanillaConsumo.xlsx')
    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Template not found at {template_path}")

    # Use data_only=False to keep formulas
    wb = openpyxl.load_workbook(template_path)
    ws = wb['Formato']

    # 1. Header Mapping - Cell positions derived from institutional template
    ws['L2'].value = consumption_record.pic_number or ''
    ws['N2'].value = consumption_record.traspaso_reference or str(consumption_record.id)
    ws['P3'].value = consumption_record.date.day
    ws['Q3'].value = consumption_record.date.month
    ws['R3'].value = consumption_record.date.year
    ws['N4'].value = consumption_record.date.isocalendar()[1]

    # 2. Details Mapping (Rows 9 to 32)
    details = consumption_record.details.all()
    start_row = 9
    for i, detail in enumerate(details):
        if i >= 24: break  # Template limit
        row = start_row + i
        
        ws[f'C{row}'].value = str(detail.location)
        ws[f'D{row}'].value = detail.product.code
        ws[f'E{row}'].value = detail.product.name
        ws[f'F{row}'].value = detail.batch or ''
        ws[f'G{row}'].value = '' # Reserved for Lote Animal
        ws[f'H{row}'].value = float(detail.quantity_solicited)
        ws[f'J{row}'].value = detail.product.unit_measure
        ws[f'O{row}'].value = float(detail.quantity_returned)
        ws[f'P{row}'].value = detail.product.unit_measure

    # 3. Footer info
    if consumption_record.responsible:
        name = consumption_record.responsible.get_full_name() or consumption_record.responsible.username
        ws['B40'].value = f"Elaborado por: {name}"

    return wb
