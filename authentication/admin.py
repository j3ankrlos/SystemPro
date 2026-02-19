from django.contrib import admin
from .models import CustomUser, Role

class RoleAdmin(admin.ModelAdmin):
    list_display = ['name']

class CustomUserAdmin(admin.ModelAdmin):
    list_display = ['username', 'nombre_corto', 'fk_rol', 'is_staff', 'is_active', 'fk_id_personal']
    search_fields = ['username', 'nombre_corto']
    list_filter = ['fk_rol', 'is_staff', 'is_active']
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Información Personal', {'fields': ('nombre_corto', 'fk_id_personal')}),
        ('Permisos ', {'fields': ('is_active', 'is_staff', 'is_superuser', 'fk_rol')}),
        ('Fechas Importantes', {'fields': ('last_login', 'fecha_registro')}),
    )
    readonly_fields = ('fecha_registro', 'last_login')

admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(Role, RoleAdmin)
