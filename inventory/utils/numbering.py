from django.db import transaction
from django.utils import timezone
from django.db.models import Max

def get_next_planilla_number(model_class, date_field='date', number_field='planilla_number'):
    """
    Generates the next sequential number for a model, resetting daily.
    Uses database locking to prevent duplicates in multi-user environments.
    """
    today = timezone.now().date()
    
    with transaction.atomic():
        # Filter records for today and lock the rows to prevent race conditions
        # We use select_for_update() to ensure only one process calculates the next number at a time
        queryset = model_class.objects.select_for_update().filter(**{f"{date_field}": today})
        
        last_number = queryset.aggregate(Max(number_field))[f"{number_field}__max"]
        
        if last_number is not None:
            return last_number + 1
        else:
            return 1
