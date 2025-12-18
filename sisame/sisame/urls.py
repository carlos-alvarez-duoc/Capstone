from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    # ============================================================
    # === 1. ADMINISTRADOR DE DJANGO (OPCIONAL INTERNO) ===
    # ============================================================
    path('admin/', admin.site.urls),

    # ============================================================
    # === 2. APLICACIÓN PRINCIPAL (CORE) ===
    # ============================================================
    # Incluye todas las rutas del sistema principal (home, login, dashboards, alumnos, fichas, etc.)
    path('', include('core.urls')),

    # ============================================================
    # === 3. APLICACIÓN ADMINISTRACIÓN (NAMESPACE REGISTRADO) ===
    # ============================================================
    # Esta línea SOLUCIONA el error:
    # django.urls.exceptions.NoReverseMatch: 'administracion' is not a registered namespace
    # Permite usar correctamente rutas como {% url 'administracion:usuarios_list' %}
    path(
        'administracion/',
        include(('administracion.urls', 'administracion'), namespace='administracion')
    ),
]
