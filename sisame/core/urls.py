from django.urls import path
from . import views


# IMPORTACIÓN COMPLETA DE FICHAS (Corregida)
from core.views.views_fichas import (
    ficha_cerrar_pdf,
    solicitudes_pendientes,
    lista_fichas,
    crear_ficha,
    detalle_ficha,
    editar_ficha,
    agregar_riesgo,
    agregar_seguimiento,
    cerrar_ficha,
    crear_atencion,
)

from core.views import views_api

# IMPORTACIÓN RUTAS
from core.views.views_rutas import (
    mapa_rutas,
    guardar_ruta,
    actualizar_ruta,
    eliminar_ruta,
    listar_rutas,
)

# IMPORTACIÓN DEL DOCENTE
from core.views.views_docente import (
    fichas_docente,
    detalle_ficha_docente,
    vincular_apoderado_docente,
    solicitar_intervencion,
)

# IMPORTACIÓN DE AGENDA
from core.views.views_agenda import (
    agenda_list,
    agenda_crear,
    agenda_editar,
    agenda_cancelar,
)

# IMPORTACIÓN USUARIOS
from core.views.views_usuarios import (
    lista_usuarios,
    crear_usuario,
    editar_usuario,
)

# IMPORTACIÓN ALUMNOS
from core.views.views_alumnos import (
    lista_alumnos,
    crear_alumno,
    editar_alumno,
    eliminar_alumno,
)

# IMPORTACIÓN AUDITORÍA
from core.views.views_auditoria import (
    auditoria_admin,
    auditoria_admin_pdf,
    auditoria_admin_excel,
)

# IMPORTACIÓN REPORTES PDF
from core.views.reportes_admin import reporte_alumno_admin_pdf

urlpatterns = [
    # 1. RUTAS PRINCIPALES Y LOGIN/LOGOUT
    path('', views.home, name='home'),
    path('login/', views.login_personalizado, name='login_personalizado'),
    path('logout/', views.logout_personalizado, name='logout_personalizado'),
    path('redirigir/', views.redirigir_por_rol, name='redirigir_por_rol'),

    # 2. DASHBOARDS POR ROL
    path('admin_dashboard/', views.dashboard_admin, name='dashboard_admin'),
    path('psicologo_dashboard/', views.dashboard_psicologo, name='dashboard_psicologo'),
    path('docente_dashboard/', views.dashboard_docente, name='dashboard_docente'),

    # 3. MÓDULO DOCENTE
    path('docente/alumno/<int:alumno_id>/fichas/', fichas_docente, name='fichas_docente'),
    path('docente/ficha/<int:ficha_id>/', detalle_ficha_docente, name='detalle_ficha_docente'),
    path('docente/alumno/<int:alumno_id>/vincular_apoderado/', vincular_apoderado_docente, name='vincular_apoderado_docente'),
    path('docente/alumno/<int:alumno_id>/solicitar_intervencion/', solicitar_intervencion, name='solicitar_intervencion'),

    # 4. MÓDULO PSICÓLOGO
    path('psicologo/solicitudes/', solicitudes_pendientes, name='solicitudes_pendientes'),
    path('fichas/', lista_fichas, name='lista_fichas'),
    path('fichas/crear/', crear_ficha, name='crear_ficha'),
    path('fichas/<int:id>/', detalle_ficha, name='detalle_ficha'),
    path('fichas/<int:id>/editar/', editar_ficha, name='editar_ficha'),
    path('fichas/<int:id>/riesgo/', agregar_riesgo, name='agregar_riesgo'),
    path('fichas/<int:ficha_id>/seguimiento/', agregar_seguimiento, name='agregar_seguimiento'),
    path('fichas/<int:ficha_id>/cerrar/', cerrar_ficha, name='cerrar_ficha'),
    path('fichas/<int:ficha_id>/cierre/pdf/', ficha_cerrar_pdf, name='ficha_cerrar_pdf'),

    # 5. ATENCIONES Y AGENDA
    path('atenciones/crear/', crear_atencion, name='crear_atencion'),
    path('psicologo/agenda/', agenda_list, name='agenda_list'),
    path('psicologo/agenda/crear/', agenda_crear, name='agenda_crear'),
    path('psicologo/agenda/<int:id>/editar/', agenda_editar, name='agenda_editar'),
    path('psicologo/agenda/<int:id>/cancelar/', agenda_cancelar, name='agenda_cancelar'),

    # 6. GESTIÓN DE USUARIOS (ADM)
    path('usuarios/', lista_usuarios, name='lista_usuarios'),
    path('usuarios/crear/', crear_usuario, name='crear_usuario'),
    path('usuarios/<int:usuario_id>/editar/', editar_usuario, name='editar_usuario'),

    # 7. GESTIÓN DE ALUMNOS (ADM)
    path('alumnos/', lista_alumnos, name='lista_alumnos'),
    path('alumnos/crear/', crear_alumno, name='crear_alumno'),
    path('alumnos/<int:alumno_id>/editar/', editar_alumno, name='editar_alumno'),
    path('alumnos/<int:alumno_id>/eliminar/', eliminar_alumno, name='eliminar_alumno'),
    path('alumnos/<int:alumno_id>/reporte/pdf/', reporte_alumno_admin_pdf, name='reporte_alumno_admin_pdf'),

    # 8. REPORTES PDF
    path('reportes/alumnos/pdf/', views.reporte_alumnos_pdf, name='reporte_alumnos_pdf'),
    path('reportes/ficha/<int:ficha_id>/pdf/', views.reporte_ficha_alumno_pdf, name='reporte_ficha_alumno_pdf'),

    # 9. REPORTES ESTADÍSTICOS
    path('reportes/estadisticos/', views.ver_reportes, name='ver_reportes'),

    # 10. MAPA Y RUTAS
    path("panel/rutas/", mapa_rutas, name="admin_mapa_rutas"),
    path("panel/rutas/guardar/", guardar_ruta, name="guardar_ruta"),
    path("panel/rutas/<int:ruta_id>/actualizar/", actualizar_ruta, name="actualizar_ruta"),
    path("panel/rutas/<int:ruta_id>/eliminar/", eliminar_ruta, name="eliminar_ruta"),
    path("panel/rutas/listar/", listar_rutas, name="listar_rutas"),

    # 11. AUDITORÍAS (ADMIN)
    path("panel/auditoria/", auditoria_admin, name="auditoria_admin"),
    path("panel/auditoria/pdf/", auditoria_admin_pdf, name="auditoria_admin_pdf"),
    path("panel/auditoria/excel/", auditoria_admin_excel, name="auditoria_admin_excel"),

    # 12. API PROPIA DE NOTIFICACIONES
    path(
        'api/notificaciones/',
        views_api.api_registrar_notificacion,
        name='api_notificaciones',
    ),
]
