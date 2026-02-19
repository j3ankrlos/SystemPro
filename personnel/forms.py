from django import forms
from .models import Employee, State, Municipality, Parish

class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = [
            # Datos Personales
            'first_name', 'last_name', 'identification', 'phone',
            'state', 'municipality', 'parish', 'city', 'address',
            # Administrativos
            'date_joined', 'badge_number', 'payroll_type', 'position',
            'cost_center_area', 'assignment_area',
            'shift', 'contract_type', 'status', 'is_active', 'photo',
            # Veterinario
            'vet_college_code', 'vet_internal_code', 'vet_status', 'vet_area', 'vet_unit', 'vet_acronyms'
        ]
        widgets = {
            'date_joined': forms.DateInput(attrs={'type': 'date'}),
            'address': forms.Textarea(attrs={'rows': 2}),
            'photo': forms.FileInput(),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filtros de ubicación dinámicos
        self.fields['municipality'].queryset = Municipality.objects.none()
        self.fields['parish'].queryset = Parish.objects.none()

        if 'state' in self.data:
            try:
                state_id = int(self.data.get('state'))
                self.fields['municipality'].queryset = Municipality.objects.filter(state_id=state_id).order_by('name')
            except (ValueError, TypeError):
                pass
        elif self.instance.pk and self.instance.state:
            self.fields['municipality'].queryset = self.instance.state.municipalities.all().order_by('name')

        if 'municipality' in self.data:
            try:
                muni_id = int(self.data.get('municipality'))
                self.fields['parish'].queryset = Parish.objects.filter(municipality_id=muni_id).order_by('name')
            except (ValueError, TypeError):
                pass
        elif self.instance.pk and self.instance.municipality:
            self.fields['parish'].queryset = self.instance.municipality.parishes.all().order_by('name')

        # Atributos HTMX para carga dinámica
        from django.urls import reverse_lazy
        self.fields['state'].widget.attrs.update({
            'hx-get': reverse_lazy('ajax_load_municipalities'),
            'hx-target': '#id_municipality',
            'hx-trigger': 'change',
        })
        self.fields['municipality'].widget.attrs.update({
            'hx-get': reverse_lazy('ajax_load_parishes'),
            'hx-target': '#id_parish',
            'hx-trigger': 'change',
        })
        
        # Aplicar clases de Bootstrap a todos los campos
        for name, field in self.fields.items():
            if name != 'is_active':
                field.widget.attrs.update({'class': 'form-control bg-dark text-white border-secondary'})
            if field.required:
                field.label = f"{field.label} *"

class ExcelImportForm(forms.Form):
    excel_file = forms.FileField(
        label="Archivo Excel (.xlsx)",
        help_text="Seleccione un archivo Excel con la estructura de personal requerida.",
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.xlsx'})
    )
