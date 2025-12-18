# ======================================
# === AGENDA DE SESIONES (PSICÓLOGO) ===
# ======================================

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages

from ..models import Agenda
from ..forms import AgendaForm


# -----------------------------
#        LISTAR CITAS
# -----------------------------
@login_required
def agenda_list(request):
    """
    Muestra la lista de citas del psicólogo logueado.
    Solo las citas creadas por él mismo.
    """
    citas = Agenda.objects.filter(psicologo=request.user).order_by("fecha", "hora")
    return render(request, "psicologo/agenda_list.html", {"citas": citas})


# -----------------------------
#        CREAR NUEVA CITA
# -----------------------------
@login_required
def agenda_crear(request):
    if request.method == "POST":
        form = AgendaForm(request.POST, user=request.user) 
        if form.is_valid():
            cita = form.save(commit=False)
            cita.psicologo = request.user
            cita.save()
            messages.success(request, "Cita creada correctamente.")
            return redirect("agenda_list")
    else:
        form = AgendaForm(user=request.user) 

    return render(
        request,
        "psicologo/agenda_form.html",
        {"form": form, "titulo": "Nueva Cita"}
    )

# -----------------------------
#         EDITAR CITA EXISTENTE
# -----------------------------
@login_required
def agenda_editar(request, id):
    """
    Permite al psicólogo editar una cita existente.
    Solo puede modificar sus propias citas.
    """
    cita = get_object_or_404(Agenda, id=id, psicologo=request.user)
    if request.method == "POST":
        form = AgendaForm(request.POST, instance=cita)
        if form.is_valid():
            form.save()
            messages.success(request, "Cita actualizada correctamente.")
            return redirect("agenda_list")
    else:
        form = AgendaForm(instance=cita)

    return render(
        request,
        "psicologo/agenda_form.html",
        {"form": form, "titulo": "Editar Cita"}
    )


# -----------------------------
#          CANCELAR CITA
# -----------------------------
@login_required
def agenda_cancelar(request, id):
    """
    Cambia el estado de una cita a CANCELADA.
    No la elimina físicamente de la base de datos.
    """
    cita = get_object_or_404(Agenda, id=id, psicologo=request.user)
    cita.estado = "CANCELADA"
    cita.save()
    messages.warning(request, "La cita ha sido cancelada.")
    return redirect("agenda_list")
