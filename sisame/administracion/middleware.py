# administracion/middleware.py
import threading

_thread_locals = threading.local()

def CurrentUserMiddleware(get_response):
    def middleware(request):
        _thread_locals.user = getattr(request, 'user', None)
        return get_response(request)
    return middleware

def get_current_user():
    return getattr(_thread_locals, 'user', None)
