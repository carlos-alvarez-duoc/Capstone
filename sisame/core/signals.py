# core/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from .models import Atencion

@receiver(post_save, sender=Atencion)
def notificar_cita(sender, instance, created, **kwargs):
    if created:
        alumno = instance.ficha.alumno
        # aquí usarías el correo real del apoderado
        send_mail(
            subject='Cita agendada',
            message=f'Se ha agendado una cita para {alumno.nombre} el {instance.fecha}',
            from_email=None,
            recipient_list=['apoderado@ejemplo.cl'],
        )
