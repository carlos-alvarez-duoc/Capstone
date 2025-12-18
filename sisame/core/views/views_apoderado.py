# ============================================================
# MÓDULO: VISTAS APODERADO (LECTURA DE FICHAS DE SUS HIJOS)
# ============================================================

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponseForbidden
from ..models import Alumno, Ficha


@login_required
def fichas_de_hijo(request, alumno_id):
    """
    Lista las fichas clínicas de un alumno que pertenece al apoderado autenticado.
    """
    alumno = get_object_or_404(Alumno, id=alumno_id)

    if alumno.apoderado != request.user:
        return HttpResponseForbidden("No tienes permiso para ver este alumno.")

    fichas = Ficha.objects.filter(alumno=alumno).order_by("-fecha_creacion")

    return render(request, "apoderado/fichas_de_hijo.html", {
        "alumno": alumno,
        "fichas": fichas,
    })


@login_required
def detalle_ficha_apoderado(request, ficha_id):
    """
    Muestra el detalle de una ficha clínica visible para el apoderado.
    """
    ficha = get_object_or_404(Ficha, id=ficha_id)

    if ficha.alumno.apoderado != request.user:
        return HttpResponseForbidden("No tienes permiso para ver esta ficha.")

    return render(request, "apoderado/detalle_ficha_apoderado.html", {
        "ficha": ficha,
    })
