from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.db import transaction
from .models import TransferRequest, InventoryA002, InventoryA006

# Note: The actual stock transfer logic is better handled in the View or specific Service method
# to better control the atomic transaction and validation.
# However, we can use signals for logging or notification if needed.

# We will implement the `approve_transfer` method in the model or a service, 
# but for now, let's keep the models clean.
