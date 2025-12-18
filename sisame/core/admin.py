from django.contrib import admin
# Importamos el nuevo modelo Apoderado (se asume que existe en .models)
from .models import Alumno, Ficha, Atencion, Agenda, Documento, Derivacion, Riesgo, Seguimiento, Apoderado


# 1. Registramos el modelo Apoderado y definimos sus search_fields
@admin.register(Apoderado)
class ApoderadoAdmin(admin.ModelAdmin):
    """Administración del nuevo modelo Apoderado (solo datos)"""
    list_display = ('RUT', 'nombre_completo', 'email', 'telefono')
    # Estos campos son OBLIGATORIOS para que funcione el autocompletado en AlumnoAdmin
    search_fields = ('RUT', 'nombre_completo', 'email')
    ordering = ('nombre_completo',)


@admin.register(Alumno)
class AlumnoAdmin(admin.ModelAdmin):
    """Administración de alumnos"""
    list_display = ('id', 'nombre', 'curso', 'nivel_riesgo', 'apoderado')
    # Corregimos el search_fields para que apunte a campos del nuevo modelo Apoderado
    search_fields = ('nombre', 'curso', 'RUT', 'apoderado__RUT', 'apoderado__nombre_completo')
    list_filter = ('nivel_riesgo', 'establecimiento')
    ordering = ('nombre',)
    # LÍNEA CORREGIDA (Se eliminó el caracter U+00A0 al final)
    autocomplete_fields = ('apoderado',)


@admin.register(Ficha)
class FichaAdmin(admin.ModelAdmin):
    """Administración de fichas clínicas"""
    list_display = ('id', 'alumno', 'psicologo', 'fecha_creacion', 'estado')
    list_filter = ('estado', 'fecha_creacion')
    search_fields = ('alumno__nombre', 'psicologo__email')
    date_hierarchy = 'fecha_creacion'
    ordering = ('-fecha_creacion',)


@admin.register(Atencion)
class AtencionAdmin(admin.ModelAdmin):
    """Administración de atenciones (sesiones clínicas)"""
    list_display = ('id', 'ficha', 'psicologo', 'fecha', 'metodo')
    search_fields = ('ficha__alumno__nombre', 'psicologo__email')
    list_filter = ('metodo', 'fecha')
    date_hierarchy = 'fecha'


@admin.register(Agenda)
class AgendaAdmin(admin.ModelAdmin):
    """Administración de agenda de sesiones"""
    list_display = ('id', 'psicologo', 'alumno', 'fecha', 'hora', 'estado')
    list_filter = ('estado', 'fecha')
    search_fields = ('psicologo__email', 'alumno__nombre')
    ordering = ('-fecha',)


@admin.register(Documento)
class DocumentoAdmin(admin.ModelAdmin):
    """Administración de documentos adjuntos"""
    list_display = ('id', 'ficha', 'nombre', 'fecha_subida')
    search_fields = ('nombre', 'ficha__alumno__nombre')
    date_hierarchy = 'fecha_subida'
    ordering = ('-fecha_subida',)


@admin.register(Derivacion)
class DerivacionAdmin(admin.ModelAdmin):
    """Administración de derivaciones"""
    list_display = ('id', 'ficha', 'destino', 'motivo', 'fecha')
    search_fields = ('ficha__alumno__nombre', 'destino')
    list_filter = ('fecha',)
    date_hierarchy = 'fecha'


@admin.register(Riesgo)
class RiesgoAdmin(admin.ModelAdmin):
    """Administración de niveles o tipos de riesgo"""
    list_display = ('id', 'ficha', 'nivel', 'descripcion')
    search_fields = ('ficha__alumno__nombre', 'descripcion')
    list_filter = ('nivel',)
    ordering = ('nivel',)


@admin.register(Seguimiento)
class SeguimientoAdmin(admin.ModelAdmin):
    list_display = ('ficha', 'fecha', 'autor', 'observacion')
    search_fields = ('ficha__alumno__nombre', 'psicologo__email', 'observacion')
    list_filter = ('fecha',)
    date_hierarchy = 'fecha'