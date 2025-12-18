# MÓDULO: DASHBOARDS Y REDIRECCIÓN POR ROL

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.http import HttpResponseForbidden
from django.utils import timezone
from ..models import Alumno, Ficha, Agenda
from django.db.models import Q
from django.db.models import Count

# ============================================================
# === REDIRECCIÓN SEGÚN ROL ===
# ============================================================

@login_required
def redirigir_por_rol(request):
    """Redirige al usuario autenticado al dashboard correspondiente según su rol."""
    user = request.user

    if user.rol == "ADM":
        return redirect("dashboard_admin")
    elif user.rol == "PSI":
        return redirect("dashboard_psicologo")
    elif user.rol == "DOC":
        return redirect("dashboard_docente")
    return redirect("login_personalizado")


# ============================================================
# === DASHBOARD: ADMINISTRADOR ===
# ============================================================

@login_required
def dashboard_admin(request):
    """Panel principal del administrador del sistema."""
    if request.user.rol != "ADM":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")
    
    return render(request, "admin/dashboard_admin.html")


# ============================================================
# === DASHBOARD: PSICÓLOGO ===
# ============================================================

@login_required
def dashboard_psicologo(request):
    """Panel del psicólogo — muestra resumen de sus fichas y alumnos."""
    if request.user.rol != "PSI":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    user = request.user

    total_fichas = Ficha.objects.filter(psicologo=user).count()
    total_alumnos = (
        Alumno.objects
        .filter(fichas__psicologo=user)
        .distinct()
        .count()
    )

    fichas_recientes = (
        Ficha.objects
        .filter(psicologo=user)
        .select_related("alumno")
        .order_by("-fecha_creacion")[:5]
    )

    hoy = timezone.now().date()
    citas_pendientes = (
        Agenda.objects
        .filter(
            psicologo=user,
            estado="PENDIENTE",
            fecha__gte=hoy,
        )
        .count()
    )

    context = {
        "total_fichas": total_fichas,
        "alumnos": total_alumnos,
        "fichas_recientes": fichas_recientes,
        "citas_pendientes": citas_pendientes,
    }

    return render(request, "psicologo/dashboard_psicologo.html", context)


# ============================================================
# === DASHBOARD: DOCENTE ===
# ============================================================

@login_required
def dashboard_docente(request):
    """
    Panel del docente:
    - Sin búsqueda: muestra solo los alumnos asignados al docente.
    - Con búsqueda (campo 'rut'): busca en TODOS los alumnos por RUT o nombre,
      para que cualquier docente pueda encontrarlos aunque no estén asignados.
    """
    if getattr(request.user, "rol", None) != "DOC":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    query_rut = (request.GET.get("rut") or "").strip()

    # --- 1) Alumnos asignados al docente (vista por defecto) ---
    alumnos_asignados = (
        Alumno.objects.filter(docentes=request.user)
        .select_related("apoderado")
        .order_by("nombre")
        .distinct()
    )

    alumnos = alumnos_asignados
    mensaje_busqueda = ""
    busqueda_exitosa = False

    if query_rut:
        alumnos = (
            Alumno.objects.filter(
                Q(RUT__icontains=query_rut) | Q(nombre__icontains=query_rut)
            )
            .select_related("apoderado")
            .order_by("nombre")
            .distinct()
        )

        if alumnos.exists():
            mensaje_busqueda = (
                f"Se encontraron {alumnos.count()} alumno(s) coincidente(s) "
                f"con «{query_rut}» (búsqueda en todos los alumnos)."
            )
            busqueda_exitosa = True
        else:
            mensaje_busqueda = (
                f"No se encontró ningún alumno con RUT o nombre que contenga «{query_rut}»."
            )
            busqueda_exitosa = False

    context = {
        "alumnos": alumnos,
        "query_rut": query_rut,
        "mensaje_busqueda": mensaje_busqueda,
        "busqueda_exitosa": busqueda_exitosa,
    }
    return render(request, "docente/dashboard_docente.html", context)
