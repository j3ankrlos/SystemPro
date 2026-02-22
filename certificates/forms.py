from django import forms
from django.urls import reverse_lazy
from django.utils import timezone
from django.db.models import Q
from personnel.models import Employee
from .models import DeathCertificate, DeathCause, AffectedSystem, AnimalStatus

class DeathCertificateForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        today = timezone.now().date()
        if 'date_issued' not in self.initial:
            self.initial['date_issued'] = today
        if 'death_date' not in self.initial:
            self.initial['death_date'] = today
            
        # Filter employees for "Reportado" (notification_status)
        # Showing only Supervisors or Encargados
        supervisors = Employee.objects.filter(
            Q(position__name__icontains='SUPERVISOR') | 
            Q(position__name__icontains='ENCARGADO')
        ).filter(is_active=True).order_by('first_name')
        
        choices = [('', 'Seleccionar trabajador...')]
        for emp in supervisors:
            # Get first part of first_name and last_name
            f_name = emp.first_name.strip().split(' ')[0] if emp.first_name else ""
            l_name = emp.last_name.strip().split(' ')[0] if emp.last_name else ""
            display_name = f"{f_name} {l_name} ({emp.identification})".strip()
            choices.append((display_name, display_name))

        self.fields['notification_status'].widget = forms.Select(
            attrs={'class': 'form-select bg-dark text-white border-secondary select-searchable'},
            choices=choices
        )

        # These are handled in the view or have defaults, so we make them not required in form validation
        self.fields['certificate_number'].required = False
        self.fields['species'].required = False

    class Meta:
        model = DeathCertificate
        fields = [
            'certificate_number', 'date_issued',
            'vet_cedula', 'vet_name', 'vet_college_code', 'vet_mpps_code', 'production_area',
            'animal_id', 'batch', 'state', 'gestation_length', 'weight', 'sex', 'location', 'section', 'corral',
            'identification_number', 'species', 'age',
            'death_date', 'death_type', 'cause', 'system_affected', 'breed', 'notification_status',
            'external_eval', 'internal_eval', 'medical_observations',
            'photo_ear_tag', 'photo_tattoo', 'photo_other', 'no_backup',
            'supervisor'
        ]
        widgets = {
            'certificate_number': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'readonly': 'readonly'}),
            'date_issued': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-control bg-dark text-white border-secondary', 'type': 'date'}),
            
            # Veterinarian
            'vet_cedula': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'readonly': 'readonly'}),
            'vet_name': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'readonly': 'readonly'}),
            'vet_college_code': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'readonly': 'readonly'}),
            'vet_mpps_code': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'readonly': 'readonly'}),
            'production_area': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'readonly': 'readonly'}),

            # Animal
            'animal_id': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary'}),
            'batch': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary'}),
            'state': forms.Select(attrs={'class': 'form-select bg-dark text-white border-secondary'}),
            'gestation_length': forms.NumberInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'placeholder': 'Días/Semanas'}),
            'weight': forms.NumberInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'step': '0.01'}),
            'sex': forms.Select(
                choices=[('', '---------'), ('HEMBRA', 'HEMBRA'), ('MACHO', 'MACHO')],
                attrs={'class': 'form-select bg-dark text-white border-secondary'}
            ),
            'location': forms.Select(attrs={
                'class': 'form-select bg-dark text-white border-secondary select-searchable',
                'hx-get': reverse_lazy('ajax_get_sections'),
                'hx-target': '#id_section',
                'hx-trigger': 'change'
            }),
            'section': forms.Select(attrs={'class': 'form-select bg-dark text-white border-secondary'}),
            'corral': forms.NumberInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'placeholder': 'N° de Corral'}),
            'identification_number': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary'}),
            'species': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary'}),
            'age': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary'}),

            # Death Details
            'death_date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-control bg-dark text-white border-secondary', 'type': 'date'}),
            'death_type': forms.Select(attrs={'class': 'form-select bg-dark text-white border-secondary'}),
            'cause': forms.Select(attrs={'class': 'form-select bg-dark text-white border-secondary select-cause-dynamic'}),
            'system_affected': forms.Select(attrs={'class': 'form-select bg-dark text-white border-secondary select-system-dynamic'}),
            'breed': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary'}),
            'notification_status': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary'}),

            # Evaluations
            'external_eval': forms.Textarea(attrs={'class': 'form-control bg-dark text-white border-secondary', 'rows': 3}),
            'internal_eval': forms.Textarea(attrs={'class': 'form-control bg-dark text-white border-secondary', 'rows': 3}),
            'medical_observations': forms.Textarea(attrs={'class': 'form-control bg-dark text-white border-secondary', 'rows': 3}),
            
            # Photos
            'photo_ear_tag': forms.FileInput(attrs={'class': 'form-control bg-dark text-white border-secondary'}),
            'photo_tattoo': forms.FileInput(attrs={'class': 'form-control bg-dark text-white border-secondary'}),
            'photo_other': forms.FileInput(attrs={'class': 'form-control bg-dark text-white border-secondary'}),
            'no_backup': forms.CheckboxInput(attrs={'class': 'form-check-input bg-dark border-secondary'}),

            'supervisor': forms.Select(attrs={'class': 'form-select bg-dark text-white border-secondary'}),
        }

    def clean_cause(self):
        cause_val = self.data.get('cause')
        system_val = self.data.get('system_affected')
        
        if not cause_val:
            return None
            
        # If it's a numeric ID, it's an existing cause
        if cause_val.isdigit():
            return DeathCause.objects.get(pk=cause_val)
            
        # Otherwise, it's a new cause name. We need a system.
        if not system_val:
            raise forms.ValidationError("Para crear una causa nueva debe seleccionar primero un Sistema Afectado.")
            
        # Find the system object
        try:
            if system_val.isdigit():
                system = AffectedSystem.objects.get(pk=system_val)
            else:
                # System might also be new if they typed it
                system, _ = AffectedSystem.objects.get_or_create(name=system_val.upper().strip())
        except Exception:
            raise forms.ValidationError("Sistema inválido seleccionado.")

        # Create or get the new cause
        cause, created = DeathCause.objects.get_or_create(
            name=cause_val.upper().strip(),
            system=system
        )
        return cause

class DeathCauseForm(forms.ModelForm):
    class Meta:
        model = DeathCause
        fields = ['name', 'system']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'placeholder': 'Nombre de la causa'}),
            'system': forms.Select(attrs={'class': 'form-select bg-dark text-white border-secondary select-system-dynamic'}),
        }

    def clean_system(self):
        system_val = self.data.get('system')
        if not system_val:
            return None
        
        # If it's a numeric ID, it's an existing system
        if system_val.isdigit():
            return AffectedSystem.objects.get(pk=system_val)
        
        # Otherwise, it's a new system name
        system, created = AffectedSystem.objects.get_or_create(name=system_val.upper().strip())
        return system
