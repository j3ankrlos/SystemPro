import logging
from django.conf import settings

logger = logging.getLogger('security')

class SecurityLoggingMiddleware:
    """
    Middleware to log security-related events:
    - Failed login attempts
    - Access to the administration site
    - Access to sensitive inventory modules
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # We process the response first to check the status code
        response = self.get_response(request)
        
        # Log failed login attempts
        if request.path == '/login/' and request.method == 'POST' and response.status_code == 200:
            if not request.user.is_authenticated:
                ip = self.get_client_ip(request)
                logger.warning(f"SECURITY: Intento de login FALLIDO desde IP: {ip} para el usuario: {request.POST.get('username')}")
        
        # Log access to administrative or sensitive areas
        if request.user.is_authenticated:
            if request.path.startswith('/admin/') or '/approve/' in request.path or '/reject/' in request.path:
                ip = self.get_client_ip(request)
                logger.info(f"SECURITY: Acceso SENSIBLE por {request.user.username} a {request.path} desde IP: {ip}")
            
        return response

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
