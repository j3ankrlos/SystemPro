from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings

class AffectedSystem(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name=_("Sistema Afectado"))
    def __str__(self): return self.name
    class Meta:
        verbose_name = _("Sistema Afectado")
        verbose_name_plural = _("Sistemas Afectados")

class DeathCause(models.Model):
    name = models.CharField(max_length=150, verbose_name=_("Causa de Baja"))
    system = models.ForeignKey(AffectedSystem, on_delete=models.CASCADE, related_name='causes', verbose_name=_("Sistema"))
    def __str__(self): return self.name
    class Meta:
        verbose_name = _("Causa de Baja")
        verbose_name_plural = _("Causas de Baja")
        unique_together = ('name', 'system')

class AnimalStatus(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name=_("Estatus Animal"))
    def __str__(self): return self.name
    class Meta:
        verbose_name = _("Estatus Animal")
        verbose_name_plural = _("Estatus de Animales")

class Nave(models.Model):
    name = models.CharField(max_length=50, unique=True, verbose_name=_("Nave"))
    def __str__(self): return self.name
    class Meta:
        verbose_name = _("Nave")
        verbose_name_plural = _("Naves")

class BarnSection(models.Model):
    nave = models.ForeignKey(Nave, on_delete=models.CASCADE, related_name='sections', verbose_name=_("Nave"))
    name = models.CharField(max_length=50, verbose_name=_("Sección"))
    def __str__(self): return self.name
    class Meta:
        verbose_name = _("Sección de Nave")
        verbose_name_plural = _("Secciones de Nave")
        unique_together = ('nave', 'name')

class DeathCertificate(models.Model):
    """
    Model for Death Certificates (Certificados de Baja).
    """
    class DeathType(models.TextChoices):
        CESAREA = "CESAREA", _("Cesárea")
        NATURAL = "NATURAL", _("Natural")
        SACRIFICIO = "SACRIFICIO", _("Sacrificio")

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", _("Activo")
        VOIDED = "VOIDED", _("Anulado")

    certificate_number = models.CharField(max_length=50, unique=True, verbose_name=_("N° Certificado/Correlativo"))
    correlative = models.IntegerField(unique=True, null=True, blank=True, verbose_name=_("Correlativo Numérico"))
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE, verbose_name=_("Estado"))
    
    # Void Data
    void_reason = models.TextField(blank=True, null=True, verbose_name=_("Motivo de Anulación"))
    voided_at = models.DateTimeField(null=True, blank=True, verbose_name=_("Fecha/Hora de Anulación"))
    voided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='voided_certificates', verbose_name=_("Anulado Por"))

    date_issued = models.DateField(verbose_name=_("Fecha de Emisión"))
    
    # Veterinarian Data (Auto-populated from User profile)
    vet_cedula = models.CharField(max_length=20, default="", verbose_name=_("Cédula"))
    vet_name = models.CharField(max_length=150, default="", verbose_name=_("Veterinario"))
    vet_college_code = models.CharField(max_length=50, blank=True, verbose_name=_("Cod. Colegio"))
    vet_mpps_code = models.CharField(max_length=50, blank=True, verbose_name=_("Cod. M.P.P.S."))
    production_area = models.CharField(max_length=100, blank=True, verbose_name=_("Área de Producción"))
    production_unit = models.CharField(max_length=150, blank=True, verbose_name=_("Unidad de Producción"))
    vet_acronyms = models.CharField(max_length=50, blank=True, verbose_name=_("Siglas"))

    # Animal Data (Semoviente)
    animal_id = models.CharField(max_length=50, verbose_name=_("ID/Código Animal"))
    batch = models.CharField(max_length=50, blank=True, verbose_name=_("Lote"))
    
    # Updated state to FK to AnimalStatus
    state = models.ForeignKey(AnimalStatus, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Estatus Animal"))
    gestation_length = models.IntegerField(blank=True, null=True, verbose_name=_("Largo de Gestación (Días/Semanas)"))
    
    weight = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, verbose_name=_("Peso (Kg)"))
    sex = models.CharField(max_length=20, blank=True, null=True, verbose_name=_("Sexo"))
    
    # Updated Location structure
    location = models.ForeignKey(Nave, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Nave"))
    section = models.ForeignKey(BarnSection, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Sección"))
    corral = models.IntegerField(blank=True, null=True, verbose_name=_("Corral"))

    # Legacy/Optional Fields
    identification_number = models.CharField(max_length=50, blank=True, null=True, verbose_name=_("Número de Identificación"))
    species = models.CharField(max_length=100, verbose_name=_("Especie"))
    age = models.CharField(max_length=50, blank=True, null=True, verbose_name=_("Edad"))
    
    # Death Details
    death_date = models.DateField(verbose_name=_("Fecha de Baja"))
    death_type = models.CharField(max_length=50, choices=DeathType.choices, default=DeathType.NATURAL, verbose_name=_("Tipo/Motivo de Baja"))
    
    # Updated to FKs
    cause = models.ForeignKey(DeathCause, on_delete=models.PROTECT, verbose_name=_("Causa de Baja"))
    system_affected = models.ForeignKey(AffectedSystem, on_delete=models.PROTECT, verbose_name=_("Sistema Afectado"))
    
    breed = models.CharField(max_length=100, blank=True, null=True, verbose_name=_("Raza"))
    notification_status = models.CharField(max_length=50, blank=True, verbose_name=_("Reportado"))

    # Evaluations
    external_eval = models.TextField(blank=True, verbose_name=_("Evaluación Externa"))
    internal_eval = models.TextField(blank=True, verbose_name=_("Evaluación Interna"))
    medical_observations = models.TextField(blank=True, null=True, verbose_name=_("Observaciones Médicas (Legacy)"))
    
    # Photos
    photo_ear_tag = models.ImageField(upload_to='certificates/photos/', blank=True, null=True, verbose_name=_("Foto Arete"))
    photo_tattoo = models.ImageField(upload_to='certificates/photos/', blank=True, null=True, verbose_name=_("Foto Tatuaje"))
    photo_other = models.ImageField(upload_to='certificates/photos/', blank=True, null=True, verbose_name=_("Foto Otra"))
    no_backup = models.BooleanField(default=False, verbose_name=_("Sin Respaldo"))
    
    veterinarian = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='certificates_signed', verbose_name=_("Veterinario Responsable"))
    
    supervisor_approval = models.BooleanField(default=False, verbose_name=_("Aprobación Supervisor"))
    supervisor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='certificates_approved', verbose_name=_("Supervisor que Aprueba"))
    
    # Persistent Documents
    pdf_file = models.FileField(upload_to='certificates/pdfs/', null=True, blank=True, verbose_name=_("Archivo PDF"))

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Certificado #{self.certificate_number} - {self.animal_id}"

    class Meta:
        verbose_name = _("Certificado de Baja")
        verbose_name_plural = _("Certificados de Baja")
