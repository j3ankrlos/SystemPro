import json
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import CreateView, ListView, DetailView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from django.http import HttpResponse
from django.utils import timezone
from .models import DeathCertificate, AffectedSystem, DeathCause, AnimalStatus, Nave, BarnSection
from .forms import DeathCertificateForm, DeathCauseForm
from django.conf import settings
from pathlib import Path
import openpyxl
from openpyxl.utils import get_column_letter

from django.views.generic import CreateView, ListView, DetailView, TemplateView, UpdateView, DeleteView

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

class DeathCertificateListView(LoginRequiredMixin, ListView):
    model = DeathCertificate
    template_name = 'certificates/certificate_list.html'
    context_object_name = 'certificates'
    paginate_by = 20
    ordering = ['-created_at']

class DeathCertificateCreateView(LoginRequiredMixin, CreateView):
    model = DeathCertificate
    form_class = DeathCertificateForm
    template_name = 'certificates/certificate_form.html'
    success_url = reverse_lazy('certificate_list')

    def get_initial(self):
        initial = super().get_initial()
        today = timezone.now().date()
        initial['date_issued'] = today
        initial['death_date'] = today
        
        user = self.request.user
        if hasattr(user, 'fk_id_personal') and user.fk_id_personal:
            emp = user.fk_id_personal
            initial['vet_cedula'] = emp.identification
            initial['vet_name'] = f"{emp.first_name} {emp.last_name}"
            initial['vet_college_code'] = emp.vet_college_code or ""
            initial['vet_mpps_code'] = emp.vet_internal_code or ""
            if emp.vet_unit:
                initial['production_area'] = emp.vet_unit.name
        
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Create a mapping of cause ID to its system ID for frontend automation
        mapping = {cause.id: cause.system_id for cause in DeathCause.objects.all()}
        context['cause_system_map'] = mapping
        return context

    def form_valid(self, form):
        form.instance.veterinarian = self.request.user
        
        # Ensure fields are populated even if they were missing in the form (e.g. read-only)
        user = self.request.user
        if hasattr(user, 'fk_id_personal') and user.fk_id_personal:
            emp = user.fk_id_personal
            if not form.instance.vet_cedula:
                form.instance.vet_cedula = emp.identification
            if not form.instance.vet_name:
                form.instance.vet_name = f"{emp.first_name} {emp.last_name}"
            if not form.instance.vet_college_code:
                form.instance.vet_college_code = emp.vet_college_code or ""
            if not form.instance.vet_mpps_code:
                form.instance.vet_mpps_code = emp.vet_internal_code or ""
            if not form.instance.production_area and emp.vet_unit:
                form.instance.production_area = emp.vet_unit.name
                
        if not form.instance.certificate_number:
            # Auto-generate: C-YYYYMM-XXXX
            today_str = timezone.now().strftime('%Y%m')
            last_cert = DeathCertificate.objects.filter(certificate_number__startswith=f"C-{today_str}").order_by('certificate_number').last()
            if last_cert:
                try:
                    last_seq = int(last_cert.certificate_number.split('-')[-1])
                    new_seq = last_seq + 1
                except ValueError:
                    new_seq = 1
            else:
                new_seq = 1
            form.instance.certificate_number = f"C-{today_str}-{new_seq:04d}"
        return super().form_valid(form)

def export_certificate_excel(request, pk):
    """
    Export certificate to Excel using 'PlanillaCertificado.xlsx' from media/templates/excel.
    """
    cert = get_object_or_404(DeathCertificate, pk=pk)
    template_path = Path(settings.MEDIA_ROOT) / 'templates' / 'excel' / 'PlanillaCertificado.xlsx'
    
    if template_path.exists():
        wb = openpyxl.load_workbook(template_path)
        ws = wb.active
        # Coordenadas extraídas del análisis de PlanillaCertificado.xlsx
        ws['F7'] = cert.certificate_number
        ws['L7'] = cert.date_issued.strftime('%d/%m/%Y') if cert.date_issued else ""
        
        ws['D11'] = cert.animal_id
        ws['I11'] = cert.identification_number
        
        ws['D13'] = cert.species
        ws['I13'] = cert.breed
        
        ws['D15'] = cert.age
        ws['I15'] = float(cert.weight) if cert.weight else 0
        
        ws['D17'] = cert.sex
        ws['I17'] = cert.get_death_type_display()
        
        ws['B21'] = cert.cause.name if cert.cause else ""
        ws['B25'] = cert.medical_observations
        
        # Location mapping (Assuming coordinates based on typical forms if not explicit)
        # We can add these if we know the cells, for now at least ensure fallback is robust.
        
        # Firmas/Pies
        ws['C32'] = cert.vet_name
    else:
        # Fallback simple
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Certificado"
        ws.append(["Campo", "Valores"])
        data = [
            ("N° Certificado", cert.certificate_number),
            ("ID Animal", cert.animal_id),
            ("Causa", cert.cause.name if cert.cause else ""),
            ("Nave", cert.location.name if cert.location else ""),
            ("Sección", cert.section.name if cert.section else ""),
            ("Corral", cert.corral),
        ]
        for row in data:
            ws.append(row)
        
    filename = f"Certificado_{cert.certificate_number}.xlsx"
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response
