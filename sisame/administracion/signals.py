from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Auditoria
from administracion.middleware import get_current_user   

MODELOS_AUDITORIA = ['Alumno','FichaAlumno','Atencion','Derivacion','Documento','Riesgo']

def model_instance_repr(instance):
    return f"{instance.__class__.__name__} (id={getattr(instance,'id',None)})"

@receiver(post_save)
def registrar_creacion_actualizacion(sender, instance, created, **kwargs):
    if sender.__name__ in MODELOS_AUDITORIA:
        accion = 'Creado' if created else 'Actualizado'
        Auditoria.objects.create(
            usuario=get_current_user(),  
            accion=f"{accion} {sender.__name__}",
            detalle=model_instance_repr(instance)
        )

@receiver(post_delete)
def registrar_eliminacion(sender, instance, **kwargs):
    if sender.__name__ in MODELOS_AUDITORIA:
        Auditoria.objects.create(
            usuario=get_current_user(), 
            accion=f"Eliminado {sender.__name__}",
            detalle=model_instance_repr(instance)
        )
