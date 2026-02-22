import os
import time
import threading
from django.conf import settings
from django.http import HttpResponse

# Global to track the last heartbeat
LAST_HEARTBEAT = time.time()

def shutdown_checker():
    """Background thread that checks for inactivity and stops the process."""
    while True:
        time.sleep(5)
        # Si no hay señales por más de 5 minutos (300s), cerrar el servidor.
        # Este margen protege contra navegadores que ponen pestañas en suspensión.
        if time.time() - LAST_HEARTBEAT > 300:
            print("[INFO] No se detecto ninguna ventana abierta tras 5 minutos. Cerrando servidor...")
            os._exit(0)

class HeartbeatMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        # Start the checker thread exactly once
        if not hasattr(settings, '_HEARTBEAT_STARTED'):
            settings._HEARTBEAT_STARTED = True
            thread = threading.Thread(target=shutdown_checker, daemon=True)
            thread.start()

    def __call__(self, request):
        # Cada petición refresca el contador de vida del servidor (incluyendo login y latidos)
        global LAST_HEARTBEAT
        LAST_HEARTBEAT = time.time()

        if request.path == '/heartbeat/':
            return HttpResponse("ok")
        
        return self.get_response(request)

class InactivityMiddleware:
    """
    Middleware that tracks real user interaction.
    Excludes background requests: /heartbeat/ and /api/notifications/
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            # Paths to ignore (background processes)
            ignored_paths = ['/heartbeat/', '/api/notifications/']
            
            # If it's a "real" request (not ignored), update last activity
            if not any(request.path.startswith(path) for path in ignored_paths):
                request.session['last_real_activity'] = time.time()
                request.session.modified = True
                # print(f"[DEBUG] Actividad REAL detectada en {request.path}. Timestamp actualizado.")
            else:
                # If it's an ignored request, check if we should expire anyway
                last_activity = request.session.get('last_real_activity')
                
                # Inicializar si no existe (primera vez o sesión antigua)
                if not last_activity:
                    request.session['last_real_activity'] = time.time()
                    request.session.modified = True
                    last_activity = request.session['last_real_activity']

                elapsed = time.time() - last_activity
                
                # Se usa el valor de settings.SESSION_COOKIE_AGE (por defecto 600s / 10 min)
                if elapsed > settings.SESSION_COOKIE_AGE:
                    from django.contrib.auth import logout
                    username = request.user.username
                    logout(request)
                    print(f"[SECURITY] BLOQUEO POR INACTIVIDAD ({elapsed:.1f}s). Usuario: {username}")
                    
                    # Retornamos 401 para AJAX. El JS en base.html recargará la página.
                    return HttpResponse("Session expired", status=401)
        
        return self.get_response(request)
