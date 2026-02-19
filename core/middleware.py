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
        # If no heartbeat for more than 30 seconds, shutdown
        if time.time() - LAST_HEARTBEAT > 30:
            print("[INFO] No se detecto actividad en el navegador. Cerrando el servidor...")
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
        global LAST_HEARTBEAT
        LAST_HEARTBEAT = time.time()
        
        if request.path == '/heartbeat/':
            return HttpResponse("ok")
        
        return self.get_response(request)
