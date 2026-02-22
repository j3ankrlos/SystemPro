from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.db import models
from django.utils.translation import gettext_lazy as _

class SystemPermission(models.Model):
    code = models.CharField(max_length=100, unique=True, verbose_name=_("Código de Permiso"))
    description = models.CharField(max_length=255, verbose_name=_("Descripción"))
    module = models.CharField(max_length=50, verbose_name=_("Módulo"))

    class Meta:
        verbose_name = _("Permiso de Sistema")
        verbose_name_plural = _("Permisos de Sistema")
        ordering = ['module', 'code']

    def __str__(self):
        return f"{self.module} | {self.description}"

class Role(models.Model):
    name = models.CharField(max_length=50, unique=True, verbose_name=_("Nombre del Rol"))
    permissions = models.ManyToManyField(SystemPermission, blank=True, related_name='roles', verbose_name=_("Permisos"))
    
    class Meta:
        verbose_name = _("Rol")
        verbose_name_plural = _("Roles")

    def __str__(self):
        return self.name

class CustomUserManager(BaseUserManager):
    def create_user(self, username, password=None, **extra_fields):
        if not username:
            raise ValueError(_('The Username field must be set'))
        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        return self.create_user(username, password, **extra_fields)

class CustomUser(AbstractBaseUser):
    # Standard id field
    id = models.AutoField(primary_key=True)
    
    username = models.CharField(
        _("username"),
        max_length=150,
        unique=True,
        db_column='Usuario',
        error_messages={
            "unique": _("A user with that username already exists."),
        },
    )
    
    password = models.CharField(_("password"), max_length=128, db_column='Password')

    # Django built-in permission fields
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_superuser = models.BooleanField(default=False)
    
    # Legacy-specific fields
    fk_id_personal = models.ForeignKey(
        'personnel.Employee', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        db_column='FK_IdPersonal',
        verbose_name=_("Personal"),
        related_name='user_profile'
    )
    
    nombre_corto = models.CharField(
        max_length=200, 
        db_column='NombreCorto', 
        verbose_name=_("Nombre Corto"), 
        blank=True
    )
    
    fk_id_estatus = models.IntegerField(
        default=2, 
        db_column='FK_IdEstatus', 
        verbose_name=_("Estatus")
    )
    
    fk_rol = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        db_column='FK_Rol',
        verbose_name=_("Rol"),
        related_name='users'
    )
    
    fecha_registro = models.DateTimeField(
        auto_now_add=True, 
        db_column='FechaRegistro', 
        verbose_name=_("Fecha Registro")
    )

    objects = CustomUserManager()

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ()

    class Meta:
        db_table = 'authentication_customuser'
        verbose_name = _("Usuario")
        verbose_name_plural = _("Usuarios")

    def __str__(self):
        return self.username

    # Mandatory methods for AbstractBaseUser with Admin
    def has_perm(self, perm, obj=None):
        if self.is_active and self.is_superuser:
            return True
        if self.fk_rol:
            return self.fk_rol.permissions.filter(code=perm).exists()
        return False

    def has_perms(self, perm_list, obj=None):
        """
        Returns True if the user has each of the specified permissions.
        If obj is passed, the check is for the specific object.
        """
        return all(self.has_perm(perm, obj) for perm in perm_list)

    def has_module_perms(self, app_label):
        if self.is_active and self.is_superuser:
            return True
        if self.fk_rol:
            return self.fk_rol.permissions.filter(module=app_label).exists()
        return False
