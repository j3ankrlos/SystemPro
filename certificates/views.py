import json
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import CreateView, ListView, DetailView, TemplateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from django.http import HttpResponse
from django.utils import timezone
from django.contrib import messages
from .models import DeathCertificate, AffectedSystem, DeathCause, AnimalStatus, Nave, BarnSection
from .forms import DeathCertificateForm, DeathCauseForm
from django.conf import settings
from pathlib import Path
import openpyxl
from openpyxl.utils import get_column_letter
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.core.files.base import ContentFile
import io
from .utils.pdf_export import export_certificate_to_pdf

def get_sections_by_nave(request):
    nave_id = request.GET.get('location')
    sections = BarnSection.objects.filter(nave_id=nave_id).order_by('name')
    return render(request, 'certificates/section_options.html', {'sections': sections})

class DeathCauseManageView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = DeathCause
    form_class = DeathCauseForm
    template_name = 'certificates/cause_manage.html'
    success_url = reverse_lazy('cause_manage')

    def test_func(self):
        return self.request.user.has_perm('certificates.manage_causes')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['causes'] = DeathCause.objects.all().order_by('name')
        return context

class DeathCauseUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = DeathCause
    form_class = DeathCauseForm
    template_name = 'certificates/cause_edit_partial.html'
    success_url = reverse_lazy('cause_manage')

    def test_func(self):
        return self.request.user.has_perm('certificates.manage_causes')

    def form_valid(self, form):
        response = super().form_valid(form)
        if self.request.headers.get('HX-Request'):
            return HttpResponse(status=204, headers={'HX-Trigger': 'causeChanged'})
        return response

class DeathCauseDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = DeathCause
    success_url = reverse_lazy('cause_manage')

    def test_func(self):
        return self.request.user.has_perm('certificates.manage_causes')

    def post(self, request, *args, **kwargs):
        cause = self.get_object()
        # Check if the cause is used in any certificate
        if cause.deathcertificate_set.exists():
            messages.error(request, f"No se puede eliminar la causa '{cause.name}' porque ya está siendo usada en certificados.")
            return redirect('cause_manage')
        
        messages.warning(request, f"La causa '{cause.name}' ha sido eliminada.")
        return super().post(request, *args, **kwargs)

class DeathCauseCreatePartialView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = DeathCause
    form_class = DeathCauseForm
    template_name = 'certificates/cause_modal_partial.html'

    def test_func(self):
        return self.request.user.has_perm('certificates.manage_causes')

    def form_valid(self, form):
        self.object = form.save()
        if self.request.headers.get('HX-Request'):
            # Return new cause info in header for the frontend to pick up
            return HttpResponse(status=204, headers={
                'HX-Trigger': json.dumps({
                    'causeCreated': {
                        'id': self.object.id,
                        'name': self.object.name,
                        'system_id': self.object.system_id,
                        'system_name': self.object.system.name if self.object.system else ""
                    }
                })
            })
        return redirect('cause_manage')

class RoleRequiredMixin(UserPassesTestMixin):
    allowed_roles = []
    
    def test_func(self):
        if self.request.user.is_superuser:
            return True
        if not self.request.user.fk_rol:
            return False
        return self.request.user.fk_rol.name in self.allowed_roles

class DeathCertificateListView(LoginRequiredMixin, ListView):
    model = DeathCertificate
    template_name = 'certificates/certificate_list.html'
    context_object_name = 'certificates'
    paginate_by = 10
    ordering = ['-created_at']

class DeathCertificateDetailView(LoginRequiredMixin, DetailView):
    model = DeathCertificate
    template_name = 'certificates/certificate_detail.html'
    context_object_name = 'cert'

def _generate_pdf_file(cert):
    """
    Helper to generate and save the PDF file to the model instance.
    """
    buffer = io.BytesIO()
    try:
        export_certificate_to_pdf(cert, buffer)
        buffer.seek(0)
        content = buffer.getvalue()
        filename = f"Certificado_{cert.certificate_number}.pdf"
        
        # If there's an existing file, delete it to avoid duplicates/orphans
        if cert.pdf_file:
            try:
                cert.pdf_file.delete(save=False)
            except:
                pass
                
        cert.pdf_file.save(filename, ContentFile(content), save=True)
        return True
    except Exception as e:
        print(f"Error generating PDF for cert {cert.id}: {e}")
        return False

class DeathCertificateCreateView(LoginRequiredMixin, RoleRequiredMixin, CreateView):
    model = DeathCertificate
    form_class = DeathCertificateForm
    template_name = 'certificates/certificate_form.html'
    success_url = reverse_lazy('certificate_list')
    allowed_roles = ['Veterinario']

    def get_initial(self):
        initial = super().get_initial()
        user = self.request.user
        if hasattr(user, 'fk_id_personal') and user.fk_id_personal:
            emp = user.fk_id_personal
            initial['vet_cedula'] = emp.identification
            initial['vet_name'] = f"{emp.first_name} {emp.last_name}"
            initial['vet_college_code'] = emp.vet_college_code or ""
            initial['vet_mpps_code'] = emp.vet_internal_code or ""
            if emp.vet_area:
                initial['production_area'] = emp.vet_area.name
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Pass a map of causes to their systems for JS automation
        causes = DeathCause.objects.all().select_related('system')
        context['cause_system_map'] = json.dumps({c.id: c.system.id for c in causes})
        return context

    def form_valid(self, form):
        user = self.request.user
        form.instance.veterinarian = user
        
        # Snapshot vet + production data from employee profile at time of creation
        if hasattr(user, 'fk_id_personal') and user.fk_id_personal:
            emp = user.fk_id_personal
            form.instance.vet_cedula = emp.identification
            form.instance.vet_name = f"{emp.first_name} {emp.last_name}"
            form.instance.vet_college_code = emp.vet_college_code or ""
            form.instance.vet_mpps_code = emp.vet_internal_code or ""
            # Area of Production (H19)
            form.instance.production_area = emp.vet_area.name if emp.vet_area else ""
            # Production Unit (A21)
            form.instance.production_unit = emp.vet_unit.name if emp.vet_unit else ""
            # Acronyms / Siglas (I5)
            form.instance.vet_acronyms = emp.vet_acronyms or ""

        if not form.instance.species:
            form.instance.species = "Porcino"

        with transaction.atomic():
            # Get latest correlative with a lock
            last_cert = DeathCertificate.objects.select_for_update().order_by('-correlative').first()
            new_correlative = (last_cert.correlative + 1) if (last_cert and last_cert.correlative) else 1
            
            form.instance.correlative = new_correlative
            form.instance.certificate_number = str(new_correlative)
            
            response = super().form_valid(form)
            
            # Generate PDF automatically on create
            _generate_pdf_file(self.object)
            
            return response

    def form_invalid(self, form):
        return super().form_invalid(form)

class DeathCertificateUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = DeathCertificate
    form_class = DeathCertificateForm
    template_name = 'certificates/certificate_form.html'
    success_url = reverse_lazy('certificate_list')

    def test_func(self):
        obj = self.get_object()
        user = self.request.user
        # Admin can edit anything. Veterinarios only their own.
        if user.is_superuser or (user.fk_rol and user.fk_rol.name in ["Gerente", "Admin"]):
            return True
        return obj.veterinarian == user

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        causes = DeathCause.objects.all().select_related('system')
        context['cause_system_map'] = json.dumps({c.id: c.system.id for c in causes})
        context['is_update'] = True
        return context

    def form_valid(self, form):
        # We MUST ensure the original veterinarian doesn't change even if edited by admin
        original_obj = self.get_object()
        form.instance.veterinarian = original_obj.veterinarian
        # Keep original correlative and number
        form.instance.correlative = original_obj.correlative
        form.instance.certificate_number = original_obj.certificate_number
        
        response = super().form_valid(form)
        
        # Re-generate PDF on update to ensure it's current
        _generate_pdf_file(self.object)
        
        return response

@login_required
@require_POST
def void_certificate(request, pk):
    """
    Voids a death certificate. Requires a reason and valid permissions.
    """
    cert = get_object_or_404(DeathCertificate, pk=pk)
    user = request.user
    
    # Permission Check: Admin, Supervisor or the specific Veterinarian who created it
    is_admin = user.is_superuser or (user.fk_rol and user.fk_rol.name in ["Gerente", "Admin", "Gestor"])
    is_creator = cert.veterinarian == user
    
    if not (is_admin or is_creator):
        messages.error(request, "No tienes permiso para anular este certificado.")
        return redirect('certificate_list')
    
    reason = request.POST.get('void_reason', '').strip()
    if not reason:
        messages.error(request, "Es obligatorio proporcionar un motivo para la anulación.")
        return redirect('certificate_list')
        
    try:
        with transaction.atomic():
            cert.status = DeathCertificate.Status.VOIDED
            cert.void_reason = reason
            cert.voided_at = timezone.now()
            cert.voided_by = user
            cert.save()
            
            # Re-generate PDF with the VOIDED watermark
            if _generate_pdf_file(cert):
                messages.warning(request, f"Certificado #{cert.certificate_number} ha sido ANULADO exitosamente.")
            else:
                messages.error(request, f"Certificado anulado, pero hubo un error generando el PDF visual.")
                
    except Exception as e:
        messages.error(request, f"Error al anular el certificado: {str(e)}")
        
    return redirect('certificate_list')

@login_required
def export_certificate_pdf(request, pk):
    """
    Exports a death certificate to PDF using the Excel template and xlwings.
    Ensures the PDF is generated and saved if it doesn't exist.
    """
    cert = get_object_or_404(DeathCertificate, pk=pk)
    
    # If the PDF doesn't exist, generate it now
    if not cert.pdf_file:
        if not _generate_pdf_file(cert):
            messages.error(request, "Error al generar el PDF.")
            return redirect('certificate_list')

    try:
        filename = f"Certificado_{cert.certificate_number}.pdf"
        response = HttpResponse(cert.pdf_file.read(), content_type='application/pdf')
        response['Content-Disposition'] = f'inline; filename="{filename}"'
        return response
    except Exception as e:
        messages.error(request, f"Ocurrió un error al leer el archivo: {str(e)}")
        return redirect('certificate_list')
