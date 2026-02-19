from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from inventory.models import InventoryA002, InventoryA006, TransferRequest
from personnel.models import Employee
from certificates.models import DeathCertificate

@login_required
def dashboard(request):
    """
    Main dashboard view.
    """
    recent_requests = TransferRequest.objects.order_by('-created_at')[:3]
    recent_certs = DeathCertificate.objects.order_by('-created_at')[:3]
    
    activities = []
    for req in recent_requests:
        activities.append({
            'type': 'Solicitud',
            'desc': f"Solicitud {req.id} - {req.get_status_display()}",
            'date': req.created_at,
            'url': f"/inventory/requests/{req.id}/"
        })
    for cert in recent_certs:
        activities.append({
            'type': 'Certificado',
            'desc': f"Certificado {cert.certificate_number} - {cert.animal_id}",
            'date': cert.created_at,
            'url': f"/certificates/{cert.id}/"
        })
    
    # Sort by date
    activities.sort(key=lambda x: x['date'], reverse=True)
    
    context = {
        'total_products_a002': InventoryA002.objects.count(),
        'total_products_a006': InventoryA006.objects.count(),
        'pending_requests': TransferRequest.objects.filter(status=TransferRequest.Status.PENDING).count(),
        'low_stock_a006': InventoryA006.objects.filter(stock__lte=10).count(),
        'total_employees': Employee.objects.filter(is_active=True).count(),
        'recent_activities': activities[:5],
    }
    return render(request, 'core/dashboard.html', context)
