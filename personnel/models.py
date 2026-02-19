from django.db import models
from django.utils.translation import gettext_lazy as _

class State(models.Model):
    name = models.CharField(max_length=100, verbose_name=_("Estado"))
    def __str__(self): return self.name

class Municipality(models.Model):
    state = models.ForeignKey(State, on_delete=models.CASCADE, related_name='municipalities')
    name = models.CharField(max_length=100, verbose_name=_("Municipio"))
    def __str__(self): return self.name

class Parish(models.Model):
    municipality = models.ForeignKey(Municipality, on_delete=models.CASCADE, related_name='parishes')
    name = models.CharField(max_length=100, verbose_name=_("Parroquia"))
    def __str__(self): return self.name

class Position(models.Model):
    name = models.CharField(max_length=100, verbose_name=_("Cargo"))
    def __str__(self): return self.name

class AssignmentArea(models.Model):
    name = models.CharField(max_length=100, verbose_name=_("Área de Asignación"))
    def __str__(self): return self.name

class CostCenterArea(models.Model):
    name = models.CharField(max_length=100, verbose_name=_("Área Centro Costo"))
    code = models.CharField(max_length=50, verbose_name=_("Centro de Costo"))
    def __str__(self): return f"{self.name} ({self.code})"

class Shift(models.Model):
    name = models.CharField(max_length=100, verbose_name=_("Turno"))
    jornada = models.CharField(max_length=10, blank=True, null=True, verbose_name=_("Jornada"))
    check_in = models.TimeField(blank=True, null=True, verbose_name=_("Hora Entrada"))
    check_out = models.TimeField(blank=True, null=True, verbose_name=_("Hora Salida"))
    def __str__(self): return self.name

class ContractType(models.Model):
    name = models.CharField(max_length=100, verbose_name=_("Tipo de Contrato"))
    def __str__(self): return self.name

class PersonnelStatus(models.Model):
    name = models.CharField(max_length=100, verbose_name=_("Estatus Personnel"))
    def __str__(self): return self.name

class ProductionUnit(models.Model):
    name = models.CharField(max_length=150, verbose_name=_("Unidad de Producción"))
    acronym = models.CharField(max_length=20, verbose_name=_("Siglas"))
    def __str__(self): return f"{self.name} ({self.acronym})"

class ProductionArea(models.Model):
    name = models.CharField(max_length=100, verbose_name=_("Area de Producción"))
    def __str__(self): return self.name

class PayrollType(models.Model):
    name = models.CharField(max_length=100, verbose_name=_("Tipo de Nómina"))
    code = models.CharField(max_length=50, blank=True, null=True, verbose_name=_("Código"))
    def __str__(self): 
        if self.code:
            return f"{self.name} ({self.code})"
        return self.name

class Employee(models.Model):
    """
    Model representing an employee, with complete legacy fields.
    """
    # Identidad
    first_name = models.CharField(max_length=100, verbose_name=_("Nombres"))
    last_name = models.CharField(max_length=100, verbose_name=_("Apellidos"))
    identification = models.CharField(max_length=20, unique=True, verbose_name=_("Cédula"))
    phone = models.CharField(max_length=20, blank=True, null=True, verbose_name=_("Teléfono"))
    
    # Ubicación
    state = models.ForeignKey(State, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Estado"))
    municipality = models.ForeignKey(Municipality, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Municipio"))
    parish = models.ForeignKey(Parish, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Parroquia"))
    city = models.CharField(max_length=100, blank=True, null=True, verbose_name=_("Ciudad"))
    address = models.TextField(blank=True, null=True, verbose_name=_("Dirección"))
    
    # Administrativos
    date_joined = models.DateField(blank=True, null=True, verbose_name=_("Fecha de Ingreso"))
    badge_number = models.CharField(max_length=50, blank=True, null=True, verbose_name=_("Número de Ficha"))
    payroll_type = models.ForeignKey(PayrollType, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Tipo de Nómina"))
    
    position = models.ForeignKey(Position, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Cargo"))
    cost_center_area = models.ForeignKey(CostCenterArea, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Área Centro Costo"))
    assignment_area = models.ForeignKey(AssignmentArea, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Área de Asignación"))
    
    shift = models.ForeignKey(Shift, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Turno"))
    contract_type = models.ForeignKey(ContractType, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Tipo de Contrato"))
    status = models.ForeignKey(PersonnelStatus, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Estatus Actual"))
    
    # Fotografía
    photo = models.ImageField(upload_to='personnel/photos/', blank=True, null=True, verbose_name=_("Fotografía"))

    # Datos Veterinario (Campos técnicos integrados)
    vet_college_code = models.CharField(max_length=50, blank=True, null=True, verbose_name=_("Cod. Colegio"))
    vet_internal_code = models.CharField(max_length=50, blank=True, null=True, verbose_name=_("Cod. M.P.P.S."))
    vet_status = models.ForeignKey(State, on_delete=models.SET_NULL, null=True, blank=True, related_name='vet_employees', verbose_name=_("Estado"))
    vet_area = models.ForeignKey(ProductionArea, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Area de Producción"))
    vet_unit = models.ForeignKey(ProductionUnit, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Unidad"))
    vet_acronyms = models.CharField(max_length=50, blank=True, null=True, verbose_name=_("Siglas"))

    is_active = models.BooleanField(default=True, verbose_name=_("Habilitado en Sistema"))

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.identification})"

    class Meta:
        verbose_name = _("Empleado")
        verbose_name_plural = _("Empleados")

class Attendance(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='attendances', verbose_name=_("Empleado"))
    date = models.DateField(auto_now_add=True, verbose_name=_("Fecha"))
    check_in = models.TimeField(blank=True, null=True, verbose_name=_("Hora Entrada"))
    check_out = models.TimeField(blank=True, null=True, verbose_name=_("Hora Salida"))
    
    class Meta:
        verbose_name = _("Asistencia")
        verbose_name_plural = _("Asistencias")
