import io
from django.contrib.auth.decorators import login_required
from django.http import (
    HttpResponse,
    HttpResponseForbidden,
)
from django.shortcuts import render
from django.db.models import Count
from django.template.loader import render_to_string
from django.utils import timezone
from xhtml2pdf import pisa
from openpyxl import Workbook
from ..models import Ficha, Atencion, Alumno


# ============================================================
# 1 VISTA PRINCIPAL HTML (Panel de auditoría)
# ============================================================

@login_required
def auditoria_admin(request):
    """
    Panel de auditoría para el ADMIN.
    Aquí se muestran métricas y enlaces a exportar PDF / Excel.
    Permite filtrar por psicólogo y rango de fechas.
    """
    if getattr(request.user, "rol", None) != "ADM":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    # ----- Filtros GET -----
    filtro_psicologo = request.GET.get("psicologo") or ""
    filtro_fecha_desde = request.GET.get("desde") or ""
    filtro_fecha_hasta = request.GET.get("hasta") or ""

    # Querysets base (ajusta nombres de campos de fecha según tus modelos)
    fichas_qs = Ficha.objects.all()
    atenciones_qs = Atencion.objects.all()

    if filtro_psicologo:
        fichas_qs = fichas_qs.filter(psicologo_id=filtro_psicologo)
        atenciones_qs = atenciones_qs.filter(psicologo_id=filtro_psicologo)

    if filtro_fecha_desde:
        # En Ficha: asumo que el campo es 'fecha_creacion'
        fichas_qs = fichas_qs.filter(fecha_creacion__date__gte=filtro_fecha_desde)
        # En Atencion: el campo se llama 'fecha'
        atenciones_qs = atenciones_qs.filter(fecha__gte=filtro_fecha_desde)

    if filtro_fecha_hasta:
        fichas_qs = fichas_qs.filter(fecha_creacion__date__lte=filtro_fecha_hasta)
        atenciones_qs = atenciones_qs.filter(fecha__lte=filtro_fecha_hasta)

    # Totales (a partir de los datos filtrados)
    total_fichas = fichas_qs.count()
    total_atenciones = atenciones_qs.count()
    # Si quieres que el total de alumnos también se filtre, puedes usar
    # Alumno.objects.filter(ficha__in=fichas_qs).distinct().count()
    total_alumnos = Alumno.objects.count()

    # Métricas por psicólogo (filtradas)
    fichas_por_psicologo = (
        fichas_qs.values("psicologo__first_name", "psicologo__last_name")
        .annotate(total=Count("id"))
        .order_by("-total")
    )

    atenciones_por_psicologo = (
        atenciones_qs.values("psicologo__first_name", "psicologo__last_name")
        .annotate(total=Count("id"))
        .order_by("-total")
    )

    # Lista de psicólogos disponibles para el filtro
    psicologos = (
        Ficha.objects.values("psicologo_id", "psicologo__first_name", "psicologo__last_name")
        .distinct()
        .order_by("psicologo__first_name", "psicologo__last_name")
    )

    context = {
        "total_alumnos": total_alumnos,
        "total_fichas": total_fichas,
        "total_atenciones": total_atenciones,
        "fichas_por_psicologo": fichas_por_psicologo,
        "atenciones_por_psicologo": atenciones_por_psicologo,
        "psicologos": psicologos,
        "filtro_psicologo": filtro_psicologo,
        "filtro_fecha_desde": filtro_fecha_desde,
        "filtro_fecha_hasta": filtro_fecha_hasta,
        "titulo": "Auditoría y Reportes",
    }
    return render(request, "admin/auditoria_admin.html", context)


# ============================================================
# 2 EXPORTAR A PDF (plantilla simplificada, sin Bootstrap)
# ============================================================

@login_required
def auditoria_admin_pdf(request):
    """
    Exporta la misma info de auditoría a un PDF simple.
    Usa una plantilla HTML SIN base.html ni Bootstrap
    para evitar errores de xhtml2pdf con CSS avanzado.
    Respeta los filtros de psicólogo y fechas.
    """
    if getattr(request.user, "rol", None) != "ADM":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    # Filtros GET (mismos que en auditoria_admin)
    filtro_psicologo = request.GET.get("psicologo") or ""
    filtro_fecha_desde = request.GET.get("desde") or ""
    filtro_fecha_hasta = request.GET.get("hasta") or ""

    fichas_qs = Ficha.objects.all()
    atenciones_qs = Atencion.objects.all()

    if filtro_psicologo:
        fichas_qs = fichas_qs.filter(psicologo_id=filtro_psicologo)
        atenciones_qs = atenciones_qs.filter(psicologo_id=filtro_psicologo)

    if filtro_fecha_desde:
        fichas_qs = fichas_qs.filter(fecha_creacion__date__gte=filtro_fecha_desde)
        atenciones_qs = atenciones_qs.filter(fecha__gte=filtro_fecha_desde)

    if filtro_fecha_hasta:
        fichas_qs = fichas_qs.filter(fecha_creacion__date__lte=filtro_fecha_hasta)
        atenciones_qs = atenciones_qs.filter(fecha__lte=filtro_fecha_hasta)

    total_fichas = fichas_qs.count()
    total_atenciones = atenciones_qs.count()
    total_alumnos = Alumno.objects.count()

    fichas_por_psicologo = (
        fichas_qs.values("psicologo__first_name", "psicologo__last_name")
        .annotate(total=Count("id"))
        .order_by("-total")
    )

    atenciones_por_psicologo = (
        atenciones_qs.values("psicologo__first_name", "psicologo__last_name")
        .annotate(total=Count("id"))
        .order_by("-total")
    )

    context = {
        "total_alumnos": total_alumnos,
        "total_fichas": total_fichas,
        "total_atenciones": total_atenciones,
        "fichas_por_psicologo": fichas_por_psicologo,
        "atenciones_por_psicologo": atenciones_por_psicologo,
        "titulo": "Auditoría y Reportes",
        "generado_en": timezone.now(),
        "filtro_psicologo": filtro_psicologo,
        "filtro_fecha_desde": filtro_fecha_desde,
        "filtro_fecha_hasta": filtro_fecha_hasta,
    }

    html = render_to_string("admin/auditoria_admin_pdf.html", context)

    pdf_file = io.BytesIO()
    pisa_status = pisa.CreatePDF(html, dest=pdf_file)

    if pisa_status.err:
        return HttpResponse(
            "Error al generar el PDF de auditoría. "
            "Revisa que la plantilla PDF no use CSS avanzado.",
            status=500,
        )

    pdf_file.seek(0)
    response = HttpResponse(pdf_file.read(), content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="auditoria_sisame.pdf"'
    return response


# ============================================================
# 3 EXPORTAR A EXCEL XLSX
# ============================================================

@login_required
def auditoria_admin_excel(request):
    """
    Exporta un resumen de fichas / atenciones por psicólogo como XLSX,
    respetando los filtros de psicólogo y rango de fechas.
    """
    if getattr(request.user, "rol", None) != "ADM":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    filtro_psicologo = request.GET.get("psicologo") or ""
    filtro_fecha_desde = request.GET.get("desde") or ""
    filtro_fecha_hasta = request.GET.get("hasta") or ""

    fichas_qs = Ficha.objects.all()
    atenciones_qs = Atencion.objects.all()

    if filtro_psicologo:
        fichas_qs = fichas_qs.filter(psicologo_id=filtro_psicologo)
        atenciones_qs = atenciones_qs.filter(psicologo_id=filtro_psicologo)

    if filtro_fecha_desde:
        fichas_qs = fichas_qs.filter(fecha_creacion__date__gte=filtro_fecha_desde)
        atenciones_qs = atenciones_qs.filter(fecha__gte=filtro_fecha_desde)

    if filtro_fecha_hasta:
        fichas_qs = fichas_qs.filter(fecha_creacion__date__lte=filtro_fecha_hasta)
        atenciones_qs = atenciones_qs.filter(fecha__lte=filtro_fecha_hasta)

    fichas_por_psicologo = (
        fichas_qs.values("psicologo__first_name", "psicologo__last_name")
        .annotate(total_fichas=Count("id"))
        .order_by("-total_fichas")
    )

    atenciones_por_psicologo = (
        atenciones_qs.values("psicologo__first_name", "psicologo__last_name")
        .annotate(total_atenciones=Count("id"))
        .order_by("-total_atenciones")
    )

    # Mapa de atenciones por nombre
    mapa_atenciones = {}
    for fila in atenciones_por_psicologo:
        nombre = f"{fila['psicologo__first_name']} {fila['psicologo__last_name']}".strip()
        mapa_atenciones[nombre] = fila["total_atenciones"]

    # Crear workbook XLSX
    wb = Workbook()
    ws = wb.active
    ws.title = "Auditoría Psicólogos"

    # Encabezado
    encabezados = ["Psicólogo", "Total Fichas", "Total Atenciones"]
    ws.append(encabezados)

    # Estilo simple de encabezado
    for cell in ws[1]:
        cell.font = cell.font.copy(bold=True)

    # Datos
    for fila in fichas_por_psicologo:
        nombre = f"{fila['psicologo__first_name']} {fila['psicologo__last_name']}".strip() or "Sin nombre"
        total_f = fila["total_fichas"]
        total_a = mapa_atenciones.get(nombre, 0)
        ws.append([nombre, total_f, total_a])

    # Ajustar un poco el ancho de las columnas
    ws.column_dimensions["A"].width = 35
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 18

    # Volcar a HttpResponse
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    response = HttpResponse(
        output.read(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="auditoria_psicologos.xlsx"'
    return response
