import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'farm_project.settings')
django.setup()

from certificates.models import Nave, BarnSection

def seed_locations():
    data = {
        'CIAP': ['A', 'B', 'C', 'D'],
        'DM1': ['A', 'B', 'C', 'D', 'E', 'F'],
        'DM2': ['A', 'B', 'C', 'D', 'E', 'F'],
        'G1': ['A', 'B', 'C', 'D', 'E', 'F'],
        'G2': ['A', 'B', 'C', 'D', 'E', 'F'],
        'G3': ['A', 'B', 'C', 'D', 'E', 'F'],
        'G4': ['A', 'B', 'C', 'D', 'E', 'F'],
        'G5': ['A', 'B', 'C', 'D', 'E', 'F'],
        'G6': ['A', 'B', 'C', 'D', 'E', 'F'],
        'G7': ['A', 'B', 'C', 'D', 'E', 'F'],
        'G8': ['A', 'B', 'C', 'D', 'E', 'F'],
        'G9': ['A', 'B', 'C', 'D', 'E', 'F'],
        'LE': ['C'],
        'M1': ['1', '2', '3', '4', '5', '6', '7', '8'],
        'M2': ['9', '10', '11', '12', '13', '14', '15', '16', '17'],
        'M3': ['18', '19', '20', '21', '22', '23', '24'],
        'M4': ['25', '26', '27', '28', '29', '30', '31', '32', '33'],
        'M5': ['34', '35', '36', '37', '38', '39', '40', '41'],
        'MP1': ['A', 'B', 'C', 'D', 'E', 'F'],
        'MP2': ['A', 'B', 'C', 'D', 'E', 'F'],
        'PASILLO': ['P'],
        'PUB1': ['C'],
        'PUB2': ['C'],
        'PUB3': ['C'],
        'RECRIA': ['1A', '1B', '2A', '2B', '3A', '3B', '4A', '4B']
    }

    print(f"Starting seeding of {len(data)} naves...")
    
    for nave_name, sections in data.items():
        nave, created = Nave.objects.get_or_create(name=nave_name)
        status = "Created" if created else "Found"
        print(f"Nave: {nave_name} ({status})")
        
        for section_name in sections:
            BarnSection.objects.get_or_create(nave=nave, name=section_name)
    
    print("Seeding completed successfully.")

if __name__ == '__main__':
    seed_locations()
