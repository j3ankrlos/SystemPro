import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'farm_project.settings')
django.setup()

from authentication.models import SystemPermission, Role

def add_permission():
    print("Adding permission: certificates.manage_causes...")
    perm, created = SystemPermission.objects.get_or_create(
        code='certificates.manage_causes',
        defaults={
            'module': 'certificates',
            'description': 'Gestionar mantenimiento de causas de muerte'
        }
    )
    if created:
        print("Permission created.")
    else:
        print("Permission already exists.")

    # Assign to Admin role (Assuming ID 1 is Admin based on previous logs)
    try:
        admin_role = Role.objects.get(id=1)
        if perm not in admin_role.permissions.all():
            admin_role.permissions.add(perm)
            print(f"Permission assigned to role: {admin_role.name}")
        else:
            print(f"Permission already assigned to role: {admin_role.name}")
    except Role.DoesNotExist:
        print("Admin role with ID 1 not found.")

if __name__ == "__main__":
    add_permission()
