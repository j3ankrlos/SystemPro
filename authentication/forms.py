from django import forms
from django.contrib.auth.forms import ReadOnlyPasswordHashField
from .models import CustomUser, Role, SystemPermission
from personnel.models import Employee

class CustomUserCreationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}), label="Contraseña")
    password_confirm = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}), label="Confirmar Contraseña")

    class Meta:
        model = CustomUser
        fields = ('username', 'fk_rol', 'fk_id_personal', 'nombre_corto', 'is_active')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name != 'is_active':
                field.widget.attrs.update({'class': 'form-control'})
            else:
                field.widget.attrs.update({'class': 'form-check-input'})
        
        if 'fk_id_personal' in self.fields:
            self.fields['fk_id_personal'].queryset = Employee.objects.all().order_by('last_name', 'first_name')
            self.fields['fk_id_personal'].label_from_instance = lambda obj: f"{obj.identification} - {obj.first_name} {obj.last_name}"

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")

        if password and password_confirm and password != password_confirm:
            raise forms.ValidationError("Las contraseñas no coinciden.")
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user

class CustomUserUpdateForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}), 
        label="Nueva Contraseña (dejar en blanco para mantener)", 
        required=False
    )

    class Meta:
        model = CustomUser
        fields = ('username', 'fk_rol', 'is_active', 'fk_id_personal', 'nombre_corto')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name != 'is_active':
                field.widget.attrs.update({'class': 'form-control'})
            else:
                field.widget.attrs.update({'class': 'form-check-input'})
        
        if 'fk_id_personal' in self.fields:
            self.fields['fk_id_personal'].queryset = Employee.objects.all().order_by('last_name', 'first_name')
            self.fields['fk_id_personal'].label_from_instance = lambda obj: f"{obj.identification} - {obj.first_name} {obj.last_name}"

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)
        if commit:
            user.save()
        return user
class RolePermissionsForm(forms.ModelForm):
    permissions = forms.ModelMultipleChoiceField(
        queryset=SystemPermission.objects.all(),
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        required=False,
        label="Permisos Asignados"
    )

    class Meta:
        model = Role
        fields = ['name', 'permissions']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['name'].widget.attrs.update({'class': 'form-control'})
        
        module_map = {
            'authentication': 'CONTROL DE ACCESO',
            'inventory': 'INVENTARIO',
            'personnel': 'PERSONAL',
            'certificates': 'CERTIFICADOS',
            'reports': 'REPORTES',
        }
        
        # Group permissions by module for better UI
        self.permissions_by_module = {}
        for perm in self.fields['permissions'].queryset:
            display_module = module_map.get(perm.module, perm.module.upper())
            if display_module not in self.permissions_by_module:
                self.permissions_by_module[display_module] = []
            self.permissions_by_module[display_module].append(perm)

class UserProfileUpdateForm(forms.ModelForm):
    """Form for users to update their own profile fields."""
    class Meta:
        model = CustomUser
        fields = ('nombre_corto',)
        widgets = {
            'nombre_corto': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. Dr. Ramos'}),
        }

class EmployeeProfileUpdateForm(forms.ModelForm):
    """Form for users to update their personal employee data."""
    class Meta:
        model = Employee
        fields = ('first_name', 'last_name', 'phone', 'photo')
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. 0412-1234567'}),
            'photo': forms.FileInput(attrs={'class': 'form-control'}),
        }

class VetProfileUpdateForm(forms.ModelForm):
    """Additional form for veterinarians to update their professional credentials."""
    class Meta:
        model = Employee
        fields = ('vet_college_code', 'vet_internal_code', 'vet_status')
        labels = {
            'vet_college_code': 'Cód. Colegio de Veterinarios',
            'vet_internal_code': 'Cód. M.P.P.S.',
            'vet_status': 'Estado',
        }
        widgets = {
            'vet_college_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. CMV-12345'}),
            'vet_internal_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. 00123'}),
            'vet_status': forms.Select(attrs={'class': 'form-select'}),
        }
