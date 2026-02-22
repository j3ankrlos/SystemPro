from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.conf import settings

class Product(models.Model):
    """
    Master product catalog.
    Maps to legacy 'Productos' but without stock (stock is in Inventory models).
    """
    code = models.CharField(max_length=50, unique=True, verbose_name=_("Código"))
    name = models.CharField(max_length=200, verbose_name=_("Producto"))
    unit_measure = models.CharField(max_length=50, verbose_name=_("Unidad de Medida (UMB)"))
    category = models.CharField(max_length=100, blank=True, null=True, verbose_name=_("Clasificación/Categoría"))
    
    # Global minimum stock alert (optional, can be per warehouse)
    min_stock_global = models.DecimalField(max_digits=12, decimal_places=3, default=0, verbose_name=_("Stock Mínimo Global"))

    def __str__(self):
        return f"{self.code} - {self.name}"

    class Meta:
        verbose_name = _("Producto")
        verbose_name_plural = _("Productos")


class InventoryA002(models.Model):
    """
    Inventory for Warehouse A002 (Main/Provider).
    """
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='inventory_a002', verbose_name=_("Producto"))
    stock = models.DecimalField(max_digits=12, decimal_places=3, default=0, verbose_name=_("Stock Actual"))
    min_stock = models.DecimalField(max_digits=12, decimal_places=3, default=0, verbose_name=_("Stock Mínimo (Alerta)"), help_text=_("Cantidad mínima para generar alertas de reabastecimiento"))
    request_quantity = models.DecimalField(max_digits=12, decimal_places=3, default=0, verbose_name=_("Cantidad a Solicitar"), help_text=_("Cantidad predeterminada para pedidos externos o internos"))
    location = models.CharField(max_length=100, blank=True, null=True, verbose_name=_("Ubicación"))
    last_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.product.name} - Stock: {self.stock}"

    @property
    def is_low_stock(self):
        """Check if stock is below minimum threshold"""
        if self.min_stock > 0:
            return self.stock < self.min_stock
        return self.stock < 10  # Default threshold if not set

    @property
    def stock_status(self):
        """Return stock status for display"""
        if self.stock == 0:
            return 'zero'
        elif self.is_low_stock:
            return 'low'
        return 'ok'

    class Meta:
        verbose_name = _("Inventario A002")
        verbose_name_plural = _("Inventarios A002")


class InventoryA006(models.Model):
    """
    Inventory for Warehouse A006 (Consumption/Farm).
    """
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='inventory_a006', verbose_name=_("Producto"))
    stock = models.DecimalField(max_digits=12, decimal_places=3, default=0, verbose_name=_("Stock Actual"))
    min_stock = models.DecimalField(max_digits=12, decimal_places=3, default=0, verbose_name=_("Stock Mínimo (Alerta)"), help_text=_("Umbral para generar alerta de stock bajo"))
    request_quantity = models.DecimalField(max_digits=12, decimal_places=3, default=0, verbose_name=_("Cantidad a Solicitar"), help_text=_("Cantidad predeterminada que se solicita a A002"))
    location = models.CharField(max_length=100, blank=True, null=True, verbose_name=_("Ubicación"))
    last_updated = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.product.name} - Stock: {self.stock}"

    @property
    def is_critical(self):
        """Check if stock is critically low"""
        if self.min_stock > 0:
            return self.stock < self.min_stock
        return self.stock < 5  # Default threshold if not set

    @property
    def stock_status(self):
        """Return stock status for display"""
        if self.stock == 0:
            return 'zero'
        elif self.is_critical:
            return 'critical'
        return 'ok'

    class Meta:
        verbose_name = _("Inventario A006")
        verbose_name_plural = _("Inventarios A006")


def transfer_pdf_upload_path(instance, filename):
    # Path: solicitudes/YYYY-MM-DD/Requester_Name/filename
    date_str = instance.created_at.strftime('%Y-%m-%d') if instance.created_at else timezone.now().strftime('%Y-%m-%d')
    user_folder = f"{instance.requester.get_full_name() or instance.requester.username}" if instance.requester else "SinSolicitante"
    user_folder = "".join([c for c in user_folder if c.isalnum() or c in (' ', '_', '-')]).strip()
    return f"solicitudes/{date_str}/{user_folder}/{filename}"

class TransferRequest(models.Model):
    """
    Header for inventory transfer requests (A002 -> A006).
    """
    class Status(models.TextChoices):
        PENDING = "PENDING", _("Pendiente")
        PRINTED = "PRINTED", _("Impreso/Enviado")
        APPROVED = "APPROVED", _("Aprobado")
        REJECTED = "REJECTED", _("Rechazado")

    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='requests_created', verbose_name=_("Solicitante"))
    approver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='requests_approved', verbose_name=_("Aprobador"))
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Fecha Solicitud"))
    updated_at = models.DateTimeField(auto_now=True)
    
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, verbose_name=_("Estado"))
    
    # Persistent PDF
    pdf_file = models.FileField(upload_to=transfer_pdf_upload_path, blank=True, null=True, verbose_name=_("Archivo PDF"))

    # Sequence number for daily reset (1, 2, 3...)
    sequence_number = models.IntegerField(null=True, blank=True, verbose_name=_("N° Planilla"))
    
    # Optional: Legacy reference or extra info
    request_number = models.CharField(max_length=50, blank=True, null=True, verbose_name=_("Referencia Externa"))
    
    observation = models.TextField(blank=True, null=True, verbose_name=_("Observaciones"))

    def save(self, *args, **kwargs):
        if not self.sequence_number:
            from .utils.numbering import get_next_planilla_number
            # For TransferRequest, we use created_at. Note: on first save, created_at is not set yet for auto_now_add.
            # We'll use timezone.now().date() as fallback.
            self.sequence_number = get_next_planilla_number(TransferRequest, date_field='created_at__date', number_field='sequence_number')
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Solicitud #{self.id} - {self.get_status_display()}"

    class Meta:
        verbose_name = _("Solicitud de Transferencia")
        verbose_name_plural = _("Solicitudes de Transferencia")
        ordering = ['-created_at']


class TransferDetail(models.Model):
    transfer_request = models.ForeignKey(TransferRequest, on_delete=models.CASCADE, related_name='details')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name=_("Producto"))
    quantity_requested = models.DecimalField(max_digits=12, decimal_places=3, verbose_name=_("Cantidad Solicitada"))
    quantity_approved = models.DecimalField(max_digits=12, decimal_places=3, blank=True, null=True, verbose_name=_("Cantidad Aprobada"))
    
    def __str__(self):
        return f"{self.product.name} - {self.quantity_requested}"


class StockEntry(models.Model):
    """
    Record of stock entries into A002.
    Supports both manual entry and bulk excel snapshot.
    """
    class EntryType(models.TextChoices):
        MANUAL = "MANUAL", _("Nota de Entrega (Manual)")
        SNAPSHOT = "SNAPSHOT", _("Carga Masiva (Excel)")

    entry_type = models.CharField(max_length=20, choices=EntryType.choices, default=EntryType.MANUAL, verbose_name=_("Tipo de Entrada"))
    document_number = models.CharField(max_length=100, blank=True, null=True, verbose_name=_("Número de Documento"))
    description = models.TextField(blank=True, null=True, verbose_name=_("Descripción/Observaciones"))
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, verbose_name=_("Usuario"))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Fecha de Registro"))

    def __str__(self):
        return f"Entrada {self.get_entry_type_display()} - {self.created_at.strftime('%d/%m/%Y')}"

    class Meta:
        verbose_name = _("Entrada de Inventario")
        verbose_name_plural = _("Entradas de Inventario")
        ordering = ['-created_at']


class StockEntryDetail(models.Model):
    """
    Items included in a StockEntry.
    """
    stock_entry = models.ForeignKey(StockEntry, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name=_("Producto"))
    quantity = models.DecimalField(max_digits=12, decimal_places=3, verbose_name=_("Cantidad"))
    batch = models.CharField(max_length=100, blank=True, null=True, verbose_name=_("Lote"))

    def __str__(self):
        return f"{self.product.name} - {self.quantity}"


class ConsumptionLocation(models.Model):
    """
    Locations for consumption (Legacy 'Naves').
    """
    name = models.CharField(max_length=100, unique=True, verbose_name=_("Ubicación"))
    farm = models.CharField(max_length=100, blank=True, null=True, verbose_name=_("Granja"))
    
    def __str__(self):
        return self.name

    class Meta:
        verbose_name = _("Ubicación")
        verbose_name_plural = _("Ubicaciones")


def consumption_pdf_upload_path(instance, filename):
    # Path: planillas/YYYY-MM-DD/Responsible_Name/filename
    date_str = instance.date.strftime('%Y-%m-%d')
    if instance.responsible:
        user_folder = f"{instance.responsible.get_full_name() or instance.responsible.username}"
    else:
        user_folder = "SinResponsable"
    # Basic sanitization
    user_folder = "".join([c for c in user_folder if c.isalnum() or c in (' ', '_', '-')]).strip()
    return f"planillas/{date_str}/{user_folder}/{filename}"

class ConsumptionRecord(models.Model):
    """
    Header for consumption planillas.
    """
    class Status(models.TextChoices):
        OPEN = "OPEN", _("Abierta")
        CLOSED = "CLOSED", _("Cerrada")

    responsible = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, verbose_name=_("Responsable"))
    
    # Calendar Date (Source for PIC calculations)
    # PIC Base Date: 27/09/1971
    date = models.DateField(default=timezone.now, verbose_name=_("Fecha"))
    
    # PIC Fields (User will explain calculation later)
    pic_number = models.CharField(max_length=50, blank=True, null=True, verbose_name=_("PIC #"))
    pic_date = models.CharField(max_length=50, blank=True, null=True, verbose_name=_("Fecha PIC"))
    
    # Legacy reference or extra info
    traspaso_reference = models.CharField(max_length=100, blank=True, null=True, verbose_name=_("N° Traspaso A006"))
    
    pdf_file = models.FileField(upload_to=consumption_pdf_upload_path, blank=True, null=True, verbose_name=_("Archivo PDF Generated"))
    
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN, verbose_name=_("Estado"))
    
    # Sequential number that resets daily (1, 2, 3...)
    planilla_number = models.IntegerField(null=True, blank=True, verbose_name=_("N° Planilla"))

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.planilla_number:
            from .utils.numbering import get_next_planilla_number
            self.planilla_number = get_next_planilla_number(ConsumptionRecord, date_field='date', number_field='planilla_number')
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Planilla {self.planilla_number or self.id} - {self.date}"

    class Meta:
        verbose_name = _("Planilla de Consumo")
        verbose_name_plural = _("Planillas de Consumo")
        ordering = ['-created_at']


class ConsumptionDetail(models.Model):
    """
    Detail lines for a consumption record.
    """
    consumption_record = models.ForeignKey(ConsumptionRecord, on_delete=models.CASCADE, related_name='details')
    location = models.ForeignKey(ConsumptionLocation, on_delete=models.CASCADE, verbose_name=_("Ubicación"))
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name=_("Producto"))
    batch = models.CharField(max_length=100, blank=True, null=True, verbose_name=_("Lote"))
    
    quantity_solicited = models.DecimalField(max_digits=12, decimal_places=3, default=0, verbose_name=_("Solicitado"))
    quantity_returned = models.DecimalField(max_digits=12, decimal_places=3, default=0, verbose_name=_("Retorno"))
    quantity_consumed = models.DecimalField(max_digits=12, decimal_places=3, default=0, verbose_name=_("Consumo"))

    def save(self, *args, **kwargs):
        # Auto-calculate consumption: Solicited - Returned
        self.quantity_consumed = self.quantity_solicited - self.quantity_returned
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product.name} - {self.location.name}"

    class Meta:
        verbose_name = _("Detalle de Consumo")
        verbose_name_plural = _("Detalles de Consumo")
