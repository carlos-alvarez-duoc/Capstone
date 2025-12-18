from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import HttpResponseForbidden
from django.db.models import Q

from ..models import Alumno
from ..forms_alumno import AlumnoForm



@login_required
def lista_alumnos(request):
    if getattr(request.user, "rol", None) != "ADM":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    query = request.GET.get("q", "").strip()
    riesgo = request.GET.get("riesgo", "").strip()

    alumnos = (
        Alumno.objects
        .select_related('apoderado')
        .order_by('curso', 'nombre')
    )

    if query:
        alumnos = alumnos.filter(
            Q(nombre__icontains=query) |
            Q(curso__icontains=query) |
            Q(RUT__icontains=query)
        )

    if riesgo:
        alumnos = alumnos.filter(nivel_riesgo=riesgo)

    return render(request, "admin/alumnos_lista.html", {
        "alumnos": alumnos,
        "query": query,
        "riesgo": riesgo,
    })


# ============================================================
# CREAR ALUMNO
# ============================================================

@login_required
def crear_alumno(request):
    if getattr(request.user, "rol", None) != "ADM":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    if request.method == "POST":
        form = AlumnoForm(request.POST)
        if form.is_valid():
            # El campo 'apoderado' ya no está en el formulario, por lo que no se toca.
            alumno = form.save(commit=False)
            alumno.save()

            # aquí viene lo importante 
            docente = form.cleaned_data.get('docente')
            if docente:
                alumno.docentes.set([docente])  # crea fila en core_alumno_docentes
            else:
                alumno.docentes.clear()

            return redirect("lista_alumnos")
    else:
        form = AlumnoForm()

    return render(request, "admin/alumno_form.html", {
        "form": form,
        "titulo": "Crear Alumno",
    })


# ============================================================
# EDITAR ALUMNO
# ============================================================

@login_required
def editar_alumno(request, alumno_id):
    if getattr(request.user, "rol", None) != "ADM":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    alumno = get_object_or_404(Alumno, id=alumno_id)

    if request.method == "POST":
        form = AlumnoForm(request.POST, instance=alumno)
        if form.is_valid():
            # El campo 'apoderado' ya no está en el formulario.
            obj = form.save(commit=False)
            obj.save()

            docente = form.cleaned_data.get('docente')
            if docente:
                obj.docentes.set([docente])
            else:
                obj.docentes.clear()

            return redirect("lista_alumnos")
    else:
        form = AlumnoForm(instance=alumno)

    return render(request, "admin/alumno_form.html", {
        "form": form,
        "titulo": "Editar Alumno",
    })


# ============================================================
# ELIMINAR ALUMNO
# ============================================================

@login_required
def eliminar_alumno(request, alumno_id):
    """Elimina un alumno del sistema."""
    if getattr(request.user, "rol", None) != "ADM":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    alumno = get_object_or_404(Alumno, id=alumno_id)
    alumno.delete()
    messages.warning(request, f"El alumno {alumno.nombre} ha sido eliminado.")
    return redirect("lista_alumnos")
