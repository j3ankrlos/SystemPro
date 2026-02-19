from django import forms
from django.forms import inlineformset_factory
from django.utils.translation import gettext_lazy as _
from .models import TransferRequest, TransferDetail, Product

class TransferRequestForm(forms.ModelForm):
    class Meta:
        model = TransferRequest
        fields = ['observation']
        widgets = {
            'observation': forms.Textarea(attrs={'class': 'form-control bg-dark text-white border-secondary', 'rows': 3, 'placeholder': 'Observaciones...'}),
        }

class TransferDetailForm(forms.ModelForm):
    class Meta:
        model = TransferDetail
        fields = ['product', 'quantity_requested']
        widgets = {
            'product': forms.Select(attrs={'class': 'form-select bg-dark text-white border-secondary product-select'}),
            'quantity_requested': forms.NumberInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'step': 'any'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter products to only those with stock > 0 in A002
        self.fields['product'].queryset = Product.objects.filter(
            inventory_a002__stock__gt=0
        ).order_by('name').distinct()

# Formset for handling multiple details
TransferDetailFormSet = inlineformset_factory(
    TransferRequest, TransferDetail,
    form=TransferDetailForm,
    extra=1,
    can_delete=True,
    min_num=1,
    validate_min=True
)


from .models import StockEntry, StockEntryDetail

class StockEntryForm(forms.ModelForm):
    class Meta:
        model = StockEntry
        fields = ['document_number', 'description']
        widgets = {
            'document_number': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'placeholder': 'Ej: Factura #123'}),
            'description': forms.Textarea(attrs={'class': 'form-control bg-dark text-white border-secondary', 'rows': 2, 'placeholder': 'Observaciones de la entrada...'}),
        }

class StockEntryDetailForm(forms.ModelForm):
    class Meta:
        model = StockEntryDetail
        fields = ['product', 'quantity', 'batch']
        widgets = {
            'product': forms.Select(attrs={'class': 'form-select bg-dark text-white border-secondary product-select'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'step': 'any'}),
            'batch': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'placeholder': 'Lote (opcional)'}),
        }

StockEntryDetailFormSet = inlineformset_factory(
    StockEntry, StockEntryDetail,
    form=StockEntryDetailForm,
    extra=5,
    can_delete=True,
    min_num=1,
    validate_min=True
)

class StockBulkUploadForm(forms.Form):
    excel_file = forms.FileField(
        label=_("Archivo Excel"),
        help_text=_("Formatos soportados: .xlsx, .xls"),
        widget=forms.FileInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'accept': '.xlsx,.xls'})
    )
    description = forms.CharField(
        label=_("Descripción de la Carga"),
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control bg-dark text-white border-secondary', 'rows': 2, 'placeholder': 'Ej: Inventario General Febrero 2024'})
    )


from .models import ConsumptionRecord, ConsumptionDetail, ConsumptionLocation

class ConsumptionRecordForm(forms.ModelForm):
    class Meta:
        model = ConsumptionRecord
        fields = ['pic_number', 'date', 'traspaso_reference']
        labels = {
            'pic_number': _("Fecha PIC"),
            'date': _("Fecha"),
        }
        widgets = {
            'pic_number': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary'}),
            'date': forms.DateInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'type': 'date'}),
            'traspaso_reference': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'placeholder': 'N° Traspaso A006 (Opcional)'}),
        }

class ConsumptionDetailForm(forms.ModelForm):
    class Meta:
        model = ConsumptionDetail
        fields = ['location', 'product', 'batch', 'quantity_solicited', 'quantity_returned']
        widgets = {
            'location': forms.Select(attrs={'class': 'form-select bg-dark text-white border-secondary product-select'}), # Reusing class for Tom Select
            'product': forms.Select(attrs={'class': 'form-select bg-dark text-white border-secondary product-select'}),
            'batch': forms.TextInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'placeholder': 'Lote'}),
            'quantity_solicited': forms.NumberInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'step': 'any'}),
            'quantity_returned': forms.NumberInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'step': 'any'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter products to only those with stock > 0 in A006 (Farm Inventory)
        self.fields['product'].queryset = Product.objects.filter(
            inventory_a006__stock__gt=0
        ).order_by('name').distinct()
        
        self.fields['location'].queryset = ConsumptionLocation.objects.all().order_by('name')

ConsumptionDetailFormSet = inlineformset_factory(
    ConsumptionRecord, ConsumptionDetail,
    form=ConsumptionDetailForm,
    extra=1,
    can_delete=True,
    max_num=24,
    validate_max=True,
    min_num=1,
    validate_min=True
)
