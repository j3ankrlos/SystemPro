from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.generic import ListView, CreateView, UpdateView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.db import models, transaction
from django.contrib.auth.decorators import login_required, user_passes_test
import pandas as pd
from datetime import datetime
from authentication.models import CustomUser, Role
from .models import (
    Employee, State, Municipality, Parish, CostCenterArea, 
    PersonnelStatus, ProductionUnit, Position, PayrollType, 
    Shift, AssignmentArea
)
from .forms import EmployeeForm

def is_admin(user):
    return user.is_active and user.is_superuser

@login_required
@user_passes_test(is_admin)
def bulk_import_personnel(request):
    if request.method == 'POST':
        form = EmployeeForm() # Just placeholder if needed, but we use ExcelImportForm
        from .forms import ExcelImportForm
        import_form = ExcelImportForm(request.POST, request.FILES)
        
        if import_form.is_valid():
            excel_file = request.FILES['excel_file']
            try:
                df = pd.read_excel(excel_file)
                
                # Check required columns
                required_cols = ['Nombres', 'Apellidos', 'Cedula']
                missing_cols = [c for c in required_cols if c not in df.columns]
                
                if missing_cols:
                    messages.error(request, f"Faltan columnas requeridas: {', '.join(missing_cols)}")
                    return render(request, 'personnel/employee_list.html', {
                        'employees': Employee.objects.all(),
                        'import_form': import_form
                    })

                # Pre-fetch or create common values
                default_role, _ = Role.objects.get_or_create(name='Gerente')
                active_status, _ = PersonnelStatus.objects.get_or_create(name='Activo')
                
                imported_count = 0
                with transaction.atomic():
                    for _, row in df.iterrows():
                        nombres = str(row.get('Nombres', '')).strip()
                        apellidos = str(row.get('Apellidos', '')).strip()
                        cedula = str(row.get('Cedula', '')).strip()
                        
                        if not nombres or not apellidos or not cedula or cedula == 'nan':
                            continue
                            
                        # Extraer campos adicionales
                        ficha = str(row.get('Ficha', '')).strip() if pd.notna(row.get('Ficha')) else None
                        telefono = str(row.get('Telefono', '')).strip() if pd.notna(row.get('Telefono')) else None
                        ciudad = str(row.get('Ciudad', '')).strip() if pd.notna(row.get('Ciudad')) else None
                        direccion = str(row.get('Direccion', '')).strip() if pd.notna(row.get('Direccion')) else None
                        
                        # Manejo de Fecha de Ingreso
                        fecha_ingreso = None
                        ingreso_val = row.get('Ingreso')
                        if pd.notna(ingreso_val):
                            if isinstance(ingreso_val, datetime):
                                fecha_ingreso = ingreso_val.date()
                            else:
                                try:
                                    fecha_ingreso = pd.to_datetime(str(ingreso_val), dayfirst=True).date()
                                except:
                                    pass

                        # Manejo de Relaciones (ForeigKeys) - Buscar inteligentemente
                        def get_related(model, value, code_field=None):
                            if pd.isna(value) or not str(value).strip():
                                return None
                            val_str = str(value).strip()
                            
                            # Intentar por nombre
                            obj = model.objects.filter(name__iexact=val_str).first()
                            if obj: return obj
                            
                            # Intentar por código/jornada si se especifica
                            if code_field:
                                obj = model.objects.filter(**{f"{code_field}__iexact": val_str}).first()
                                if obj: return obj
                            
                            # Si no existe, crear por nombre (excepto si es algo muy específico)
                            obj, _ = model.objects.get_or_create(name=val_str)
                            return obj

                        cargo = get_related(Position, row.get('Cargo'))
                        nomina = get_related(PayrollType, row.get('Tipo de Nomina'), code_field='code')
                        turno = get_related(Shift, row.get('Turno'), code_field='jornada')
                        area_asignada = get_related(AssignmentArea, row.get('Area Asignada'))
                        
                        # Centro de Costo (Doble campo)
                        cost_center = None
                        cc_code = str(row.get('Centro Costo', '')).strip() if pd.notna(row.get('Centro Costo')) else None
                        cc_area_name = str(row.get('Area Cento de costo', '')).strip() if pd.notna(row.get('Area Cento de costo')) else None
                        
                        if cc_code:
                            cost_center, _ = CostCenterArea.objects.get_or_create(
                                code=cc_code,
                                defaults={'name': cc_area_name or f"Centro {cc_code}"}
                            )
                        
                        # Create/Update Employee
                        employee, created = Employee.objects.update_or_create(
                            identification=cedula,
                            defaults={
                                'first_name': nombres,
                                'last_name': apellidos,
                                'phone': telefono,
                                'city': ciudad,
                                'address': direccion,
                                'date_joined': fecha_ingreso,
                                'badge_number': ficha,
                                'payroll_type': nomina,
                                'position': cargo,
                                'cost_center_area': cost_center,
                                'assignment_area': area_asignada,
                                'shift': turno,
                                'status': active_status,
                                'is_active': True
                            }
                        )
                        
                        # SECCION USUARIOS COMENTADA POR AHORA
                        """
                        if not CustomUser.objects.filter(fk_id_personal=employee).exists():
                            f_init = nombres.split()[0][0].upper()
                            l_name = apellidos.split()[0].capitalize()
                            username = f"{f_init}.{l_name}"
                            
                            orig_username = username
                            counter = 1
                            while CustomUser.objects.filter(username=username).exists():
                                username = f"{orig_username}{counter}"
                                counter += 1
                                
                            user = CustomUser.objects.create(
                                username=username,
                                nombre_corto=f"{nombres.split()[0]} {apellidos.split()[0]}",
                                fk_id_personal=employee,
                                fk_rol=default_role,
                                is_active=True,
                                is_staff=True
                            )
                            user.set_password(cedula)
                            user.save()
                        """
                        
                        imported_count += 1
                
                messages.success(request, f"Se han procesado {imported_count} registros de personal satisfactoriamente. (Usuarios no creados según solicitud).")
            except Exception as e:
                messages.error(request, f"Error al procesar el archivo: {str(e)}")
        else:
            messages.error(request, "Formulario inválido.")
            
    return redirect('employee_list')

class EmployeeListView(LoginRequiredMixin, ListView):
    model = Employee
    template_name = 'personnel/employee_list.html'
    context_object_name = 'employees'
    paginate_by = 20
    ordering = ['last_name', 'first_name']

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(
                models.Q(identification__icontains=q) |
                models.Q(first_name__icontains=q) |
                models.Q(last_name__icontains=q) |
                models.Q(position__name__icontains=q) |
                models.Q(assignment_area__name__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['search_query'] = self.request.GET.get('q', '')
        return ctx

class EmployeeDetailView(LoginRequiredMixin, DetailView):
    model = Employee
    template_name = 'personnel/employee_detail.html'
    context_object_name = 'employee'

class EmployeeCreateView(LoginRequiredMixin, CreateView):
    model = Employee
    form_class = EmployeeForm
    template_name = 'personnel/employee_form.html'
    success_url = reverse_lazy('employee_list')
    
    def get_context_data(self, **kwargs):
        from .models import ProductionUnit
        context = super().get_context_data(**kwargs)
        units = ProductionUnit.objects.all()
        # Pass as a simple list of dicts or just the objects
        context['production_units'] = units
        return context

    def form_valid(self, form):
        messages.success(self.request, "Trabajador registrado satisfactoriamente.")
        return super().form_valid(form)

class EmployeeUpdateView(LoginRequiredMixin, UpdateView):
    model = Employee
    form_class = EmployeeForm
    template_name = 'personnel/employee_form.html'
    success_url = reverse_lazy('employee_list')

    def get_context_data(self, **kwargs):
        from .models import ProductionUnit
        context = super().get_context_data(**kwargs)
        context['production_units'] = ProductionUnit.objects.all()
        return context

    def form_valid(self, form):
        messages.success(self.request, "Datos actualizados correctamente.")
        return super().form_valid(form)

def load_municipalities(request):
    state_id = request.GET.get('state')
    if state_id and state_id.isdigit():
        municipalities = Municipality.objects.filter(state_id=state_id).order_by('name')
    else:
        municipalities = Municipality.objects.none()
    
    return render(request, 'personnel/location_dropdown_options.html', {
        'options': municipalities,
        'placeholder': 'Seleccione un municipio'
    })

def load_parishes(request):
    municipality_id = request.GET.get('municipality')
    if municipality_id and municipality_id.isdigit():
        parishes = Parish.objects.filter(municipality_id=municipality_id).order_by('name')
    else:
        parishes = Parish.objects.none()
        
    return render(request, 'personnel/location_dropdown_options.html', {
        'options': parishes,
        'placeholder': 'Seleccione una parroquia'
    })

