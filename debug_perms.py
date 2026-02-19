import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'farm_project.settings')
django.setup()

from authentication.models import Role, CustomUser, SystemPermission

with open('perms_dump.txt', 'w', encoding='utf-8') as f:
    f.write("--- SYSTEM PERMISSIONS SAMPLE ---\n")
    for p in SystemPermission.objects.all()[:10]:
        f.write(f"Code: {p.code}, Module: {p.module}\n")

    f.write("\n--- VETERINARIO ROLE PERMISSIONS ---\n")
    vet_role = Role.objects.filter(name='Veterinario').first()
    if vet_role:
        for p in vet_role.permissions.all():
            f.write(f" - {p.code}\n")
    else:
        f.write("Role 'Veterinario' not found\n")

    f.write("\n--- USERS ---\n")
    for user in CustomUser.objects.all():
        f.write(f"User: {user.username}, Role: {user.fk_rol.name if user.fk_rol else 'None'}\n")
