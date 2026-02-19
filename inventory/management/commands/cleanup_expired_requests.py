from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from inventory.models import TransferRequest

class Command(BaseCommand):
    help = 'Elimina solicitudes de transferencia no aprobadas con más de 5 días de antigüedad'

    def handle(self, *args, **options):
        threshold_date = timezone.now() - timedelta(days=5)
        
        # We target PENDING and PRINTED requests that haven't been acted upon (not APPROVED/REJECTED)
        expired_requests = TransferRequest.objects.filter(
            status__in=[TransferRequest.Status.PENDING, TransferRequest.Status.PRINTED],
            created_at__lt=threshold_date
        )
        
        count = expired_requests.count()
        if count > 0:
            expired_requests.delete()
            self.stdout.write(self.style.SUCCESS(f'✅ Se eliminaron {count} solicitudes expiradas.'))
        else:
            self.stdout.write(self.style.NOTICE('ℹ️ No hay solicitudes expiradas para eliminar.'))
