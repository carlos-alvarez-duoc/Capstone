from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponseForbidden
from django.contrib import messages
from django import forms
from django.utils import timezone
from ..models import Alumno, Ficha, Seguimiento, SolicitudIntervencion
from ..forms_docente import VincularApoderadoForm


# ============================================================
# FORMULARIO SIMPLE para la Solicitud de Intervención
# (Definido aquí)
# ============================================================
class SolicitudIntervencionForm(forms.Form):
    motivo = forms.CharField(
        label="Motivo de la Solicitud",
        widget=forms.Textarea(
            attrs={
                "rows": 4,
                "class": "form-control",
                "placeholder": "Describa brevemente por qué solicita la intervención del psicólogo.",
            }
        ),
        required=True,
    )


@login_required
def fichas_docente(request, alumno_id):
    """
    Muestra las recomendaciones (Seguimiento) y el estado general de la ficha.
    El docente NO PUEDE ver la ficha clínica completa.
    """
    if getattr(request.user, "rol", None) != "DOC":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    alumno = get_object_or_404(Alumno, id=alumno_id)

    if alumno.docentes.exists() and not alumno.docentes.filter(id=request.user.id).exists():
        messages.error(request, "No estás asignado a este alumno.")
        return redirect("dashboard_docente")

    ultima_ficha = Ficha.objects.filter(alumno=alumno).order_by("-fecha_creacion").first()

    if ultima_ficha:
        try:
            seguimientos = ultima_ficha.seguimientos.order_by("-fecha")[:5]
        except AttributeError:
            seguimientos = Seguimiento.objects.filter(ficha=ultima_ficha).order_by("-fecha")[:5]
    else:
        seguimientos = []

    return render(
        request,
        "docente/fichas_docente.html",
        {
            "alumno": alumno,
            "ultima_ficha": ultima_ficha,
            "seguimientos": seguimientos,
            "titulo": f"Estado y Recomendaciones de {alumno.nombre}",
        },
    )


@login_required
def detalle_ficha_docente(request, ficha_id):
    """
    Redirige al docente si intenta acceder al detalle de la ficha clínica,
    ya que no debe ver información sensible.
    """
    messages.error(request, "Acceso denegado: No tienes permiso para ver los detalles clínicos de la ficha.")

    try:
        ficha = get_object_or_404(Ficha, id=ficha_id)
        return redirect("fichas_docente", alumno_id=ficha.alumno.id)
    except Exception:
        return redirect("dashboard_docente")


# ============================================================
# VINCULAR APODERADO AL ALUMNO (FUNCIÓN DEL DOCENTE)
# ============================================================
@login_required
def vincular_apoderado_docente(request, alumno_id):
    """
    Permite al docente gestionar (registrar/modificar/desvincular) un apoderado
    a un alumno específico.
    """
    if getattr(request.user, "rol", None) != "DOC":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    alumno = get_object_or_404(Alumno, id=alumno_id)

    if alumno.docentes.exists() and not alumno.docentes.filter(id=request.user.id).exists():
        messages.error(request, "No estás autorizado a modificar la información de este alumno.")
        return redirect("dashboard_docente")

    if request.method == "POST":
        form = VincularApoderadoForm(request.POST, instance=alumno)
        if form.is_valid():
            form.save(user=request.user)

            if not alumno.docentes.filter(id=request.user.id).exists():
                alumno.docentes.add(request.user)

            if form.cleaned_data.get("desvincular_apoderado"):
                messages.success(
                    request,
                    f"El apoderado ha sido desvinculado y sus datos eliminados para el alumno {alumno.nombre}.",
                )
            else:
                messages.success(
                    request,
                    f"Los datos del apoderado han sido guardados/actualizados y vinculados correctamente al alumno {alumno.nombre}.",
                )

            return redirect("dashboard_docente")
        else:
            messages.error(request, "Error al gestionar el apoderado. Revisa el formulario.")
    else:
        form = VincularApoderadoForm(instance=alumno)

    return render(
        request,
        "docente/vincular_apoderado_form.html",
        {
            "form": form,
            "alumno": alumno,
            "apoderado_actual": alumno.apoderado,
            "titulo": f"Gestionar Apoderado de {alumno.nombre}",
        },
    )


# ============================================================
# SOLICITAR INTERVENCIÓN (FUNCIÓN FALTANTE - CORREGIDA)
# ============================================================
@login_required
def solicitar_intervencion(request, alumno_id):
    """
    Permite al docente solicitar formalmente una intervención del psicólogo
    para un alumno, creando un objeto SolicitudIntervencion PENDIENTE.
    """
    if getattr(request.user, "rol", None) != "DOC":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    alumno = get_object_or_404(Alumno, id=alumno_id)

    # 1. Validación: El Apoderado debe estar vinculado.
    if not alumno.apoderado:
        messages.error(
            request,
            "Debe vincular un apoderado al alumno antes de solicitar una intervención psicológica.",
        )
        return redirect("dashboard_docente")

    # 2. Validación de Asignación
    if alumno.docentes.exists() and not alumno.docentes.filter(id=request.user.id).exists():
        messages.error(request, "No estás autorizado a solicitar intervención para este alumno.")
        return redirect("dashboard_docente")

    # 3. Validación de no duplicidad
    solicitud_existente = SolicitudIntervencion.objects.filter(
        alumno=alumno,
        estado="PENDIENTE",
    ).exists()

    if solicitud_existente:
        messages.warning(
            request,
            f"Ya existe una solicitud PENDIENTE para {alumno.nombre}. Por favor, espera la respuesta del psicólogo.",
        )
        return redirect("dashboard_docente")

    # --- Lógica principal: Guardar la Solicitud ---
    if request.method == "POST":
        form = SolicitudIntervencionForm(request.POST)
        if form.is_valid():
            motivo = form.cleaned_data["motivo"]

            # Asegurar que el docente quede asignado al alumno
            if not alumno.docentes.filter(id=request.user.id).exists():
                alumno.docentes.add(request.user)


            SolicitudIntervencion.objects.create(
                docente=request.user,
                alumno=alumno,
                motivo_docente=motivo,
                fecha_solicitud=timezone.now(),
                estado="PENDIENTE",

            )

            messages.success(
                request,
                f"Solicitud de intervención para {alumno.nombre} enviada con éxito. El Psicólogo ha sido notificado.",
            )
            return redirect("dashboard_docente")
        else:
            messages.error(request, "Error: El formulario es inválido.")
    else:
        form = SolicitudIntervencionForm()

    return render(
        request,
        "docente/solicitar_intervencion_form.html",
        {
            "form": form,
            "alumno": alumno,
            "titulo": f"Solicitar Intervención para {alumno.nombre}",
        },
    )