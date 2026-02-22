from django.shortcuts import render, redirect, get_object_or_404
from django.utils.translation import gettext_lazy as _
from django.db import transaction
from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.views.generic import CreateView, ListView, FormView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.http import HttpResponse, JsonResponse
from django.conf import settings
from django.views.decorators.http import require_POST
import openpyxl
from django.core.files.base import ContentFile
from datetime import timedelta
from django.utils import timezone

from .models import TransferRequest, TransferDetail, InventoryA002, InventoryA006, Product, StockEntry, StockEntryDetail
from .forms import TransferRequestForm, TransferDetailFormSet, StockEntryForm, StockEntryDetailFormSet, StockBulkUploadForm
from core.models import Notification
from pathlib import Path
import openpyxl
import io
from .utils.pdf_export import export_consumption_to_pdf, export_transfer_to_pdf

def _generate_consumption_pdf(record):
    """Helper to generate and save the PDF for a consumption record."""
    output = io.BytesIO()
    try:
        export_consumption_to_pdf(record, output)
        content = output.getvalue()
        filename = f"Planilla_Consumo_{record.id}_{record.date.strftime('%d-%m-%Y')}.pdf"
        if record.pdf_file:
            try:
                record.pdf_file.delete(save=False)
            except:
                pass
        record.pdf_file.save(filename, ContentFile(content), save=True)
        return True
    except Exception as e:
        print(f"Error generating PDF for consumption {record.id}: {e}")
        return False

def _generate_transfer_pdf(req):
    """Helper to generate and save the PDF for a transfer request."""
    output = io.BytesIO()
    try:
        export_transfer_to_pdf(req, output)
        content = output.getvalue()
        # Ensure we have a safe filename
        date_str = req.created_at.strftime('%d-%m-%Y') if req.created_at else timezone.now().strftime('%d-%m-%Y')
        filename = f"Solicitud_{req.id}_{date_str}.pdf"
        if req.pdf_file:
            try:
                req.pdf_file.delete(save=False)
            except:
                pass
        req.pdf_file.save(filename, ContentFile(content), save=True)
        return True
    except Exception as e:
        print(f"Error generating PDF for transfer {req.id}: {e}")
        return False


class InventoryA002ListView(LoginRequiredMixin, ListView):
    model = InventoryA002
    template_name = 'inventory/inventory_a002_list.html'
    context_object_name = 'inventory_items'
    paginate_by = 50
    
    def get_queryset(self):
        return InventoryA002.objects.select_related('product').order_by('product__name')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Product.objects.exclude(category__isnull=True).exclude(category='').values_list('category', flat=True).distinct().order_by('category')
        return context

class InventoryA006ListView(LoginRequiredMixin, ListView):
    model = InventoryA006
    template_name = 'inventory/inventory_a006_list.html'
    context_object_name = 'inventory_items'
    paginate_by = 50
    
    def get_queryset(self):
        return InventoryA006.objects.select_related('product').order_by('product__name')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Product.objects.exclude(category__isnull=True).exclude(category='').values_list('category', flat=True).distinct().order_by('category')
        return context

class TransferRequestListView(LoginRequiredMixin, ListView):
    model = TransferRequest
    template_name = 'inventory/transfer_request_list.html'
    context_object_name = 'requests'
    paginate_by = 20
    def get_queryset(self):
        # Lazy cleanup: delete unapproved requests older than 5 days
        threshold_date = timezone.now() - timedelta(days=5)
        TransferRequest.objects.filter(
            status__in=[TransferRequest.Status.PENDING, TransferRequest.Status.PRINTED],
            created_at__lt=threshold_date
        ).delete()
        
        return TransferRequest.objects.select_related('requester').order_by('-created_at')

class TransferRequestCreateView(LoginRequiredMixin, CreateView):
    model = TransferRequest
    form_class = TransferRequestForm
    template_name = 'inventory/transfer_request_form.html'
    success_url = reverse_lazy('transfer_request_list')

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        if self.request.POST:
            data['details'] = TransferDetailFormSet(self.request.POST)
        else:
            data['details'] = TransferDetailFormSet()
        return data

    def form_valid(self, form):
        context = self.get_context_data()
        details = context['details']
        if details.is_valid():
            with transaction.atomic():
                self.object = form.save(commit=False)
                self.object.requester = self.request.user
                self.object.save()
                details.instance = self.object
                details.save()
            
            # Silent PDF generation
            _generate_transfer_pdf(self.object)
                
            messages.success(self.request, 'Solicitud creada correctamente.')
            return super().form_valid(form)
        else:
            return self.render_to_response(self.get_context_data(form=form))

@login_required
def review_request(request, pk):
    """Review page for A002 to modify quantities before approval"""
    req = get_object_or_404(TransferRequest, pk=pk)
    
    if req.status != TransferRequest.Status.PENDING:
        messages.warning(request, 'Esta solicitud ya no está pendiente.')
        return redirect('transfer_request_list')
    
    return render(request, 'inventory/transfer_request_review.html', {'request': req})

@login_required
@permission_required('authentication.change_inventorya002', raise_exception=True)
def approve_request(request, pk):
    """Approve request with potentially modified quantities"""
    req = get_object_or_404(TransferRequest, pk=pk)
    
    if req.status != TransferRequest.Status.PENDING:
        messages.error(request, 'Esta solicitud ya no está pendiente.')
        return redirect('transfer_request_list')

    if request.method == 'POST':
        try:
            print(f"DEBUG: Aprobando solicitud #{req.id}")
            # print(f"DEBUG: POST data: {request.POST}")
            
            with transaction.atomic():
                total_details = int(request.POST.get('total_details', 0))
                transferred_items = []
                
                for i in range(1, total_details + 1):
                    detail_id = request.POST.get(f'detail_id_{i}')
                    quantity_val = request.POST.get(f'quantity_{i}')
                    
                    if not detail_id or quantity_val is None or quantity_val == '':
                        continue
                    
                    try:
                        detail = TransferDetail.objects.get(id=detail_id, transfer_request=req)
                        from decimal import Decimal
                        quantity_approved = Decimal(str(quantity_val))
                    except (TransferDetail.DoesNotExist, ValueError, InvalidOperation):
                        continue
                    
                    if quantity_approved < 0:
                        raise ValueError(f"Cantidad negativa no permitida para {detail.product.name}")
                    
                    if quantity_approved == 0:
                        detail.quantity_approved = 0
                        detail.save()
                        continue
                    
                    # Lock and process
                    inv_a002, _ = InventoryA002.objects.select_for_update().get_or_create(
                        product=detail.product, defaults={'stock': 0}
                    )
                    
                    if inv_a002.stock < quantity_approved:
                        raise ValueError(f"Falta stock en A002 para '{detail.product.name}'. Disponible: {inv_a002.stock}, Solicitado: {quantity_approved}")
                    
                    # Update stock
                    inv_a002.stock -= quantity_approved
                    inv_a002.save()
                    
                    inv_a006, _ = InventoryA006.objects.get_or_create(
                        product=detail.product, defaults={'stock': 0}
                    )
                    inv_a006.stock += quantity_approved
                    inv_a006.save()
                    
                    detail.quantity_approved = quantity_approved
                    detail.save()
                    
                    transferred_items.append(f"{detail.product.name} ({quantity_approved})")
                
                if not transferred_items and total_details > 0:
                     raise ValueError("No se aprobaron cantidades válidas (todas en 0 o vacías)")

                # Success finalize
                req.status = TransferRequest.Status.APPROVED
                req.approver = request.user
                req.save()
                
                # Silent PDF generation for the final approved document
                _generate_transfer_pdf(req)
                
                # Notification
                Notification.objects.create(
                    user=req.requester,
                    title='Solicitud Aprobada',
                    message=f'Tu solicitud #{req.id} ha sido aprobada. {len(transferred_items)} productos transferidos.',
                    notification_type=Notification.NotificationType.SUCCESS,
                    link_url=f'/inventory/requests/{req.id}/pdf/'
                )
                
            # Silent PDF generation for the final approved document (outside atomic for safety)
            _generate_transfer_pdf(req)
                
            messages.success(request, f'Solicitud #{req.id} aprobada exitosamente.')
            return redirect('transfer_request_list')
            
        except Exception as e:
            print(f"DEBUG ERROR: {str(e)}")
            messages.error(request, f"Error al aprobar: {str(e)}")
            # Stay on review page to fix errors
            return render(request, 'inventory/transfer_request_review.html', {'request': req})
    
    return redirect('transfer_request_list')

@login_required
@permission_required('authentication.change_inventorya002', raise_exception=True)
def reject_request(request, pk):
    """Reject a transfer request"""
    req = get_object_or_404(TransferRequest, pk=pk)
    
    if req.status != TransferRequest.Status.PENDING:
        messages.error(request, 'Esta solicitud ya no está pendiente.')
        return redirect('transfer_request_list')
    
    if request.method == 'POST':
        req.status = TransferRequest.Status.REJECTED
        req.approver = request.user
        req.save()
        
        # Silent PDF generation for the final document
        _generate_transfer_pdf(req)
        
        # Create notification for requester
        Notification.objects.create(
            user=req.requester,
            title='Solicitud Rechazada',
            message=f'Tu solicitud #{req.id} ha sido rechazada por {request.user.get_full_name() or request.user.username}.',
            notification_type=Notification.NotificationType.WARNING,
            link_url=f'/inventory/requests/{req.id}/print/'
        )
        
        messages.warning(request, f'Solicitud #{req.id} rechazada.')
    
    return redirect('transfer_request_list')

@login_required
def get_product_details(request, product_id):
    """API endpoint to get product details including minimum stock and request quantity"""
    try:
        product = Product.objects.get(id=product_id)
        # Try to get data from A006 for suggested request quantity
        request_qty = 0
        try:
            inv006 = InventoryA006.objects.get(product=product)
            request_qty = float(inv006.request_quantity)
        except InventoryA006.DoesNotExist:
            request_qty = float(product.min_stock_global)
            
        data = {
            'id': product.id,
            'code': product.code,
            'name': product.name,
            'unit_measure': product.unit_measure,
            'min_stock': float(product.min_stock_global),
            'request_quantity': request_qty,
        }
        return JsonResponse(data)
    except Product.DoesNotExist:
        return JsonResponse({'error': 'Product not found'}, status=404)

@login_required
def export_transfer_request_excel(request, pk):
    req = get_object_or_404(TransferRequest, pk=pk)
    template_path = Path(settings.MEDIA_ROOT) / 'templates' / 'excel' / 'PlanillaSolicitud.xlsx'
    
    if template_path.exists():
        wb = openpyxl.load_workbook(template_path)
        ws = wb.active
        # Helper to write to potentially merged cells (headers and detail rows)
        def write_to_cell(sheet, row, col, value):
            cell = sheet.cell(row=row, column=col)
            if isinstance(cell, openpyxl.cell.MergedCell):
                for range_ in sheet.merged_cells.ranges:
                    if cell.coordinate in range_:
                        sheet.cell(row=range_.min_row, column=range_.min_col).value = value
                        return
            cell.value = value

        # Headers (Row 7)
        write_to_cell(ws, 7, 4, req.requester.get_full_name() if req.requester.get_full_name() else req.requester.username) # D7
        write_to_cell(ws, 7, 9, str(req.id).zfill(6)) # I7
        write_to_cell(ws, 7, 12, req.created_at.strftime('%d/%m/%Y')) # L7
        
        start_row = 11
        for idx, detail in enumerate(req.details.all(), start=start_row):
            write_to_cell(ws, idx, 2, idx-start_row+1) # Column B
            write_to_cell(ws, idx, 3, detail.product.code) # Column C
            write_to_cell(ws, idx, 4, detail.product.name) # Column D
            write_to_cell(ws, idx, 8, detail.product.unit_measure) # Column H
            write_to_cell(ws, idx, 10, detail.quantity_requested) # Column J
    else:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["Código", "Producto", "Cant"])
        for d in req.details.all():
            ws.append([d.product.code, d.product.name, d.quantity_requested])
            
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="Solicitud_{req.id}.xlsx"'
    wb.save(response)
    return response

@login_required
def print_request(request, pk):
    req = get_object_or_404(TransferRequest, pk=pk)
    return render(request, 'inventory/transfer_request_print.html', {'req': req})

@login_required
@require_POST
def update_stock_a002(request):
    """Update stock and min_stock for A002 warehouse"""
    try:
        item_id = request.POST.get('item_id')
        new_stock = request.POST.get('new_stock')
        min_stock = request.POST.get('min_stock')
        request_quantity = request.POST.get('request_quantity')
        
        item = get_object_or_404(InventoryA002, id=item_id)
        if new_stock is not None and new_stock != '':
            item.stock = float(new_stock)
        if min_stock is not None and min_stock != '':
            item.min_stock = float(min_stock)
        if request_quantity is not None and request_quantity != '':
            item.request_quantity = float(request_quantity)
        item.save()
        
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
@require_POST
def update_stock_a006(request):
    """Update stock, min_stock and request_quantity for A006 warehouse"""
    try:
        item_id = request.POST.get('item_id')
        new_stock = request.POST.get('new_stock')
        min_stock = request.POST.get('min_stock')
        request_quantity = request.POST.get('request_quantity')
        
        item = get_object_or_404(InventoryA006, id=item_id)
        if new_stock is not None and new_stock != '':
            item.stock = float(new_stock)
        if min_stock is not None and min_stock != '':
            item.min_stock = float(min_stock)
        if request_quantity is not None and request_quantity != '':
            item.request_quantity = float(request_quantity)
        item.save()
        
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
def export_inventory_a002_excel(request):
    """Export A002 inventory to Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Inventario A002"
    
    # Headers
    headers = ['Código', 'Producto', 'UMB', 'Categoría', 'Stock Actual', 'Stock Mínimo (Alerta)', 'Cant. Solicitar', 'Ubicación', 'Última Actualización']
    ws.append(headers)
    
    # Data
    items = InventoryA002.objects.select_related('product').order_by('product__code')
    for item in items:
        ws.append([
            item.product.code,
            item.product.name,
            item.product.unit_measure,
            item.product.category or '-',
            float(item.stock),
            float(item.min_stock),
            float(item.request_quantity),
            item.location or '-',
            item.last_updated.strftime('%d/%m/%Y %H:%M')
        ])
    
    # Format
    for cell in ws[1]:
        cell.font = openpyxl.styles.Font(bold=True)
    
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="Inventario_A002.xlsx"'
    wb.save(response)
    return response

@login_required
def export_inventory_a006_excel(request):
    """Export A006 inventory to Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Inventario A006"
    
    # Headers
    headers = ['Código', 'Producto', 'UMB', 'Categoría', 'Stock Actual', 'Stock Mínimo (Alerta)', 'Cant. Solicitar', 'Estado', 'Última Actualización']
    ws.append(headers)
    
    # Data
    items = InventoryA006.objects.select_related('product').order_by('product__code')
    for item in items:
        status = 'Crítico' if item.is_critical else 'OK'
        ws.append([
            item.product.code,
            item.product.name,
            item.product.unit_measure,
            item.product.category or '-',
            float(item.stock),
            float(item.min_stock),
            float(item.request_quantity),
            status,
            item.last_updated.strftime('%d/%m/%Y %H:%M')
        ])
    
    # Format
    for cell in ws[1]:
        cell.font = openpyxl.styles.Font(bold=True)
    
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="Inventario_A006.xlsx"'
    wb.save(response)
    return response


class StockEntryListView(LoginRequiredMixin, ListView):
    model = StockEntry
    template_name = 'inventory/stock_entry_list.html'
    context_object_name = 'entries'
    paginate_by = 20


class StockEntryCreateView(LoginRequiredMixin, CreateView):
    model = StockEntry
    form_class = StockEntryForm
    template_name = 'inventory/stock_entry_form.html'
    success_url = reverse_lazy('stock_entry_list')

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        if self.request.POST:
            data['details'] = StockEntryDetailFormSet(self.request.POST)
        else:
            data['details'] = StockEntryDetailFormSet()
        return data

    @transaction.atomic
    def form_valid(self, form):
        context = self.get_context_data()
        details = context['details']
        if details.is_valid():
            form.instance.user = self.request.user
            form.instance.entry_type = StockEntry.EntryType.MANUAL
            self.object = form.save()
            details.instance = self.object
            details.save()
            
            # Update A002 Stock (ADDITION logic)
            for detail in details.cleaned_data:
                if not detail or detail.get('DELETE'): continue
                product = detail['product']
                qty = detail['quantity']
                
                inv, created = InventoryA002.objects.get_or_create(product=product)
                inv.stock += qty
                inv.save()
                
            messages.success(self.request, "Entrada manual registrada y stock actualizado (Suma).")
            return redirect(self.success_url)
        else:
            return self.render_to_response(self.get_context_data(form=form))


class StockEntryBulkUploadView(LoginRequiredMixin, FormView):
    form_class = StockBulkUploadForm
    template_name = 'inventory/stock_bulk_upload.html'
    success_url = reverse_lazy('stock_entry_list')

    @transaction.atomic
    def form_valid(self, form):
        excel_file = self.request.FILES['excel_file']
        description = form.cleaned_data.get('description', '')
        
        try:
            wb = openpyxl.load_workbook(excel_file, data_only=True)
            ws = wb.active
            
            # Logic: Group by code -> sum -> batch update A002 -> set others to zero
            excel_data = {} # code -> {name: x, unit: x, batch: x, total_qty: x}
            
            # Image columns: Material(A), Description(B), Lote(C), Unit(D), Libre(E)
            for row in ws.iter_rows(min_row=2, values_only=True):
                code = str(row[0]).strip() if row[0] else None
                if not code: continue
                
                name = str(row[1]).strip() if row[1] else "Producto " + code
                batch = str(row[2]).strip() if row[2] else ""
                unit = str(row[3]).strip() if row[3] else "UND"
                try:
                    qty = Decimal(str(row[4])) if row[4] is not None else Decimal('0')
                except (InvalidOperation, ValueError, TypeError):
                    qty = Decimal('0')
                
                if code in excel_data:
                    excel_data[code]['total_qty'] += qty
                else:
                    excel_data[code] = {
                        'name': name,
                        'unit': unit,
                        'batch': batch,
                        'total_qty': qty
                    }
            
            if not excel_data:
                messages.error(self.request, "El archivo Excel no parece contener datos válidos.")
                return self.form_invalid(form)

            # Create Entry header
            entry = StockEntry.objects.create(
                entry_type=StockEntry.EntryType.SNAPSHOT,
                document_number="EXCEL-" + str(excel_file.name),
                description=description,
                user=self.request.user
            )

            processed_product_ids = []
            
            # Update/Create products and set stock (OVERWRITE logic)
            for code, data in excel_data.items():
                product, p_created = Product.objects.get_or_create(
                    code=code,
                    defaults={'name': data['name'], 'unit_measure': data['unit']}
                )
                
                StockEntryDetail.objects.create(
                    stock_entry=entry, product=product,
                    quantity=data['total_qty'], batch=data['batch']
                )
                
                inv, i_created = InventoryA002.objects.get_or_create(product=product)
                inv.stock = data['total_qty']
                inv.save()
                processed_product_ids.append(product.id)
            
            InventoryA002.objects.exclude(product_id__in=processed_product_ids).update(stock=0)
            
            messages.success(self.request, f"Carga masiva completada. {len(excel_data)} productos procesados.")
            return super().form_valid(form)
            
        except Exception as e:
            messages.error(self.request, f"Error procesando Excel: {str(e)}")
            return self.form_invalid(form)


from .forms import ConsumptionRecordForm, ConsumptionDetailFormSet, ConsumptionDetailForm
from .models import ConsumptionRecord, ConsumptionDetail, ConsumptionLocation

class ConsumptionListView(LoginRequiredMixin, ListView):
    model = ConsumptionRecord
    template_name = 'inventory/consumption_list.html'
    context_object_name = 'planillas'
    paginate_by = 20

    def get_queryset(self):
        return ConsumptionRecord.objects.select_related('responsible').prefetch_related('details').order_by('-created_at')

class ConsumptionCreateView(LoginRequiredMixin, CreateView):
    model = ConsumptionRecord
    form_class = ConsumptionRecordForm
    template_name = 'inventory/consumption_form.html'
    success_url = reverse_lazy('consumption_list')

    def get_initial(self):
        initial = super().get_initial()
        initial['date'] = timezone.now().date().isoformat()
        return initial

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        if self.request.POST:
            data['details'] = ConsumptionDetailFormSet(self.request.POST)
        else:
            data['details'] = ConsumptionDetailFormSet()
        return data

    def form_valid(self, form):
        context = self.get_context_data()
        details = context['details']
        if details.is_valid():
            with transaction.atomic():
                form.instance.responsible = self.request.user
                self.object = form.save()
                details.instance = self.object
                details.save()
            
            # Silent PDF generation
            _generate_consumption_pdf(self.object)
            
            messages.success(self.request, _("Planilla de consumo creada exitosamente."))
            return super().form_valid(form)
        else:
            return self.render_to_response(self.get_context_data(form=form))

class ConsumptionUpdateView(LoginRequiredMixin, UpdateView):
    model = ConsumptionRecord
    form_class = ConsumptionRecordForm
    template_name = 'inventory/consumption_form.html'
    success_url = reverse_lazy('consumption_list')

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        if self.request.POST:
            data['details'] = ConsumptionDetailFormSet(self.request.POST, instance=self.object)
        else:
            data['details'] = ConsumptionDetailFormSet(instance=self.object)
        return data

    def form_valid(self, form):
        context = self.get_context_data()
        details = context['details']
        if details.is_valid():
            with transaction.atomic():
                # Invalidate existing PDF on update
                try:
                    if self.object.pdf_file:
                        self.object.pdf_file.delete(save=False)
                        self.object.pdf_file = None
                except:
                    pass
                
                self.object = form.save()
                details.instance = self.object
                details.save()
            
            # Silent PDF generation
            _generate_consumption_pdf(self.object)
            
            messages.success(self.request, _("Planilla de consumo actualizada exitosamente."))
            return super().form_valid(form)
        else:
            return self.render_to_response(self.get_context_data(form=form))

@login_required
def consumption_close(request, pk):
    """Close a consumption record to prevent further edits."""
    planilla = get_object_or_404(ConsumptionRecord, pk=pk)
    if planilla.status == ConsumptionRecord.Status.OPEN:
        planilla.status = ConsumptionRecord.Status.CLOSED
        planilla.save()
        # Regenerate PDF on close to ensure final data is fixed
        _generate_consumption_pdf(planilla)
        messages.success(request, _("Planilla cerrada exitosamente."))
    return redirect('consumption_list')

class ConsumptionExportPDFView(LoginRequiredMixin, View):
    def get(self, request, pk, *args, **kwargs):
        record = get_object_or_404(ConsumptionRecord, pk=pk)
        
        # If PDF doesn't exist, try to generate it now
        if not record.pdf_file or not Path(record.pdf_file.path).exists():
            if not _generate_consumption_pdf(record):
                messages.error(request, "Error al generar el PDF.")
                return redirect('consumption_list')

        try:
            filename = f"Planilla_Consumo_{record.id}_{record.date.strftime('%d-%m-%Y')}.pdf"
            from django.http import FileResponse
            response = FileResponse(record.pdf_file.open('rb'), content_type='application/pdf')
            # Serve inline to open in browser
            response['Content-Disposition'] = f'inline; filename="{filename}"'
            return response
        except Exception as e:
            messages.error(request, f"Error al abrir el PDF: {str(e)}")
            return redirect('consumption_list')

@login_required
def export_transfer_request_pdf(request, pk):
    """
    Serves the TransferRequest PDF. Generates it if missing.
    """
    req = get_object_or_404(TransferRequest, pk=pk)
    
    if not req.pdf_file:
        if not _generate_transfer_pdf(req):
            messages.error(request, "Error al generar el PDF.")
            return redirect('transfer_request_list')

    try:
        if not req.pdf_file or not Path(req.pdf_file.path).exists():
             # Last attempt to generate if field is empty or file missing
             if not _generate_transfer_pdf(req):
                 raise FileNotFoundError("El archivo no existe en el disco y la regeneración falló.")
        
        date_str = req.created_at.strftime('%d-%m-%Y') if req.created_at else timezone.now().strftime('%d-%m-%Y')
        filename = f"Solicitud_{req.id}_{date_str}.pdf"
        
        from django.http import FileResponse
        response = FileResponse(req.pdf_file.open('rb'), content_type='application/pdf')
        response['Content-Disposition'] = f'inline; filename="{filename}"'
        return response
    except Exception as e:
        messages.error(request, f"Error al abrir el PDF: {str(e)}")
        return redirect('transfer_request_list')
