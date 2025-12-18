from datetime import datetime
from io import BytesIO
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import FileResponse, HttpResponseForbidden
from django.shortcuts import render
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from ..models import Alumno, Ficha


# ============================================================
# === ENCABEZADO DE PDF
# ============================================================

def draw_page_template(canvas, doc):
    page_width, page_height = letter

    # Encabezado
    canvas.setFillColor(colors.HexColor("#004b87"))
    canvas.rect(0, page_height - 60, page_width, 40, fill=1, stroke=0)

    canvas.setFont("Helvetica-Bold", 16)
    canvas.setFillColor(colors.white)
    canvas.drawString(40, page_height - 45, "SISAME - Reporte de Alumnos")

    # Fecha y número de página
    fecha_actual = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    canvas.setFont("Helvetica", 9)
    canvas.drawString(page_width - 150, page_height - 45, f"Generado: {fecha_actual}")
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.gray)
    canvas.drawCentredString(page_width / 2, 30, f"Página {canvas.getPageNumber()}")


# ============================================================
# === REPORTE GENERAL DE ALUMNOS (PDF)
# ============================================================

@login_required
def reporte_alumnos_pdf(request):
    if getattr(request.user, "rol", None) != "ADM":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    curso = request.GET.get("curso")
    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    alumnos = (
        Alumno.objects.select_related("apoderado")
        .prefetch_related("docentes")
        .order_by("curso", "nombre")
    )

    if curso:
        alumnos = alumnos.filter(curso__icontains=curso)
    if fecha_inicio or fecha_fin:
        alumnos = alumnos.filter(
            fichas__fecha_creacion__range=[
                fecha_inicio or "1900-01-01",
                fecha_fin or "2100-01-01",
            ]
        ).distinct()

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=70,
        bottomMargin=40,
    )

    elements = []
    styles = getSampleStyleSheet()

    style_table_content = ParagraphStyle(
        "TableContent",
        parent=styles["Normal"],
        fontSize=8.5,
        alignment=1,  # CENTER
    )

    # Estilos/colores personalizados
    COLOR_PRIMARY = colors.HexColor("#004b87")
    COLOR_ACCENT = colors.HexColor("#0dcaf0")

    styles.add(
        ParagraphStyle(
            name="Heading5_Custom",
            parent=styles["Heading5"],
            fontSize=11,
            textColor=COLOR_PRIMARY,
            fontName="Helvetica-Bold",
        )
    )

    titulo = "Listado de Alumnos"
    if curso or fecha_inicio or fecha_fin:
        titulo += " (Filtrado)"

    elements.append(Paragraph(f"<b>{titulo}</b>", styles["Heading2"]))
    elements.append(Spacer(1, 6))

    if curso or fecha_inicio or fecha_fin:
        filtros = "<b>Filtros:</b> "
        if curso:
            filtros += f"Curso: <u>{curso}</u> "
        if fecha_inicio:
            filtros += f"| Desde: <u>{fecha_inicio}</u> "
        if fecha_fin:
            filtros += f"| Hasta: <u>{fecha_fin}</u>"
        elements.append(Paragraph(filtros, styles["Normal"]))
        elements.append(Spacer(1, 18))

    COLOR_HEADER = colors.HexColor("#007bff")
    COLOR_RISK_HIGH = colors.HexColor("#dc3545")
    COLOR_RISK_MEDIUM = colors.HexColor("#ffc107")
    COLOR_RISK_LOW = colors.HexColor("#28a745")

    # Encabezados
    data = [
        [
            "RUT",
            "Nombre",
            "Curso",
            "Establecimiento",
            "Riesgo",
            "Apoderado",
            "Docentes",
        ]
    ]

    for alumno in alumnos:
        # Apoderado
        apoderado = (
            getattr(alumno.apoderado, "nombre_completo", "") if alumno.apoderado else ""
        ) or "—"

        # Docentes
        docentes_list = []
        for d in alumno.docentes.all():
            df = (getattr(d, "first_name", "") or "").strip()
            dl = (getattr(d, "last_name", "") or "").strip()
            full = f"{df} {dl}".strip()
            docentes_list.append(full or getattr(d, "email", ""))
        docentes = ", ".join([x for x in docentes_list if x]) or "—"

        risk_color = {
            "ALTO": COLOR_RISK_HIGH,
            "MEDIO": COLOR_RISK_MEDIUM,
            "BAJO": COLOR_RISK_LOW,
        }.get(alumno.nivel_riesgo, colors.black)

        data.append(
            [
                Paragraph(alumno.RUT, style_table_content),
                Paragraph(alumno.nombre, style_table_content),
                Paragraph(alumno.curso, style_table_content),
                Paragraph(alumno.establecimiento, style_table_content),
                Paragraph(
                    alumno.nivel_riesgo,
                    ParagraphStyle("Risk", parent=style_table_content, textColor=risk_color),
                ),
                Paragraph(apoderado, style_table_content),
                Paragraph(docentes, style_table_content),
            ]
        )

    table = Table(
        data,
        colWidths=[
            0.8 * inch,
            1.4 * inch,
            0.7 * inch,
            1.5 * inch,
            0.8 * inch,
            1.4 * inch,
            1.4 * inch,
        ],
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), COLOR_HEADER),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dddddd")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f8ff")]),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ]
        )
    )

    elements.append(table)
    doc.build(elements, onFirstPage=draw_page_template, onLaterPages=draw_page_template)

    buffer.seek(0)
    nombre_pdf = f"reporte_alumnos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    return FileResponse(buffer, as_attachment=True, filename=nombre_pdf)


# ============================================================
# === REPORTE DE FICHA ÚNICA (PDF)
# ============================================================

@login_required
def reporte_ficha_alumno_pdf(request, ficha_id):
    """
    Genera un PDF detallado con la ficha clínica específica (ficha_id).
    Permisos: ADM y PSI.
    """
    rol = getattr(request.user, "rol", None)
    if rol not in ("ADM", "PSI"):
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=70,
        bottomMargin=40,
    )
    styles = getSampleStyleSheet()

    # Estilos personalizados
    COLOR_PRIMARY = colors.HexColor("#004b87")
    COLOR_ACCENT = colors.HexColor("#0dcaf0")

    styles.add(
        ParagraphStyle(
            name="Heading5_Custom",
            parent=styles["Heading5"],
            fontSize=11,
            textColor=COLOR_PRIMARY,
            fontName="Helvetica-Bold",
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHeader",
            parent=styles["Normal"],
            fontSize=10,
            textColor=COLOR_ACCENT,
            fontName="Helvetica-Bold",
        )
    )
    styles.add(
        ParagraphStyle(
            name="ListDetail",
            parent=styles["Normal"],
            fontSize=9.5,
            leftIndent=15,
        )
    )

    elements = []

    # 1) Ficha
    try:
        ficha = (
            Ficha.objects.select_related("psicologo", "alumno__apoderado")
            .prefetch_related("atenciones", "seguimientos", "riesgos", "derivaciones", "documentos")
            .get(id=ficha_id)
        )
    except Ficha.DoesNotExist:
        messages.error(request, f"No se encontró la Ficha Clínica con ID {ficha_id}.")
        return HttpResponseForbidden("Ficha no encontrada.")

    alumno = ficha.alumno

    # 2) Datos del Alumno
    elements.append(Paragraph("Datos Generales del Alumno", styles["Heading5_Custom"]))

    nombre_apo = (
        getattr(alumno.apoderado, "nombre_completo", "—") if getattr(alumno, "apoderado", None) else "—"
    ) or "—"

    data_alumno = [
        ["Nombre:", alumno.nombre, "RUT:", alumno.RUT],
        ["Curso:", alumno.curso, "Establecimiento:", alumno.establecimiento],
        ["Apoderado:", nombre_apo, "Nivel de Riesgo:", alumno.nivel_riesgo],
    ]
    table = Table(
        data_alumno,
        colWidths=[1.5 * inch, 2.5 * inch, 1 * inch, 2.5 * inch],
    )
    table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f0f8ff")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f0f8ff")),
            ]
        )
    )
    elements += [table, Spacer(1, 18), Paragraph("Detalle Ficha Clínica", styles["Heading5_Custom"])]

    # 3) Datos de la Ficha
    if ficha.psicologo:
        psi_fn = (getattr(ficha.psicologo, "first_name", "") or "").strip()
        psi_ln = (getattr(ficha.psicologo, "last_name", "") or "").strip()
        nombre_psico = (f"{psi_fn} {psi_ln}".strip() or getattr(ficha.psicologo, "email", "") or "—")
    else:
        nombre_psico = "—"

    elements.append(
        Paragraph(
            (
                f"<b>FICHA ID: {ficha.id}</b> | Estado: <b>{ficha.estado}</b> | "
                f"Fecha: {ficha.fecha_creacion.strftime('%d/%m/%Y')} | Psicólogo: {nombre_psico}"
            ),
            styles["Heading4"],
        )
    )
    elements.append(Spacer(1, 4))

    elements.append(Paragraph(f"<b>Motivo de consulta:</b> {ficha.motivo_consulta or '—'}", styles["Normal"]))
    elements.append(Paragraph(f"<b>Diagnóstico:</b> {ficha.diagnostico or '—'}", styles["Normal"]))
    elements.append(Paragraph(f"<b>Observaciones:</b> {ficha.observaciones or '—'}", styles["Normal"]))
    elements.append(Spacer(1, 6))

    # Atenciones
    atenciones = ficha.atenciones.all()
    elements.append(Paragraph("<b>Atenciones registradas</b>", styles["SectionHeader"]))
    if atenciones:
        data_at = [["Fecha", "Método", "Descripción", "Notas"]]
        for at in atenciones:
            data_at.append(
                [
                    Paragraph(at.fecha.strftime("%d/%m/%Y"), styles["Normal"]),
                    Paragraph(at.get_metodo_display(), styles["Normal"]),
                    Paragraph(at.descripcion or "—", styles["Normal"]),
                    Paragraph(at.notas or "—", styles["Normal"]),
                ]
            )
        table_at = Table(
            data_at,
            colWidths=[1.3 * inch, 1.2 * inch, 2.3 * inch, 1.5 * inch],
        )
        table_at.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e9f5ff")),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ]
            )
        )
        elements.append(table_at)
    else:
        elements.append(Paragraph("No hay atenciones registradas.", styles["Normal"]))
    elements.append(Spacer(1, 6))

    # Seguimientos
    seguimientos = ficha.seguimientos.all()
    elements.append(Paragraph("<b>Seguimientos</b>", styles["SectionHeader"]))
    if seguimientos:
        for seg in seguimientos:
            if seg.autor:
                au_fn = (getattr(seg.autor, "first_name", "") or "").strip()
                au_ln = (getattr(seg.autor, "last_name", "") or "").strip()
                autor_nombre = f"{au_fn} {au_ln}".strip() or getattr(seg.autor, "email", "") or "Sistema"
            else:
                autor_nombre = "Sistema"

            elements.append(
                Paragraph(
                    f"{seg.fecha.strftime('%d/%m/%Y %H:%M')} — <b>{autor_nombre}</b>: {seg.observacion}",
                    styles["ListDetail"],
                )
            )
            if seg.acciones:
                elements.append(Paragraph(f"<i>Acciones:</i> {seg.acciones}", styles["ListDetail"]))
    else:
        elements.append(Paragraph("No hay seguimientos registrados.", styles["Normal"]))
    elements.append(Spacer(1, 6))

    # Riesgos
    riesgos = ficha.riesgos.all()
    elements.append(Paragraph("<b>Niveles de riesgo</b>", styles["SectionHeader"]))
    if riesgos:
        for r in riesgos:
            elements.append(Paragraph(f"{r.get_nivel_display()}: {r.descripcion}", styles["ListDetail"]))
    else:
        elements.append(Paragraph("No hay registros de riesgo.", styles["Normal"]))

    elements.append(Spacer(1, 14))

    doc.build(elements, onFirstPage=draw_page_template, onLaterPages=draw_page_template)
    buffer.seek(0)

    nombre_pdf = f"ficha_clinica_{ficha_id}_{alumno.nombre.replace(' ', '_')}.pdf"
    return FileResponse(buffer, as_attachment=True, filename=nombre_pdf)


# ============================================================
# === REPORTES ESTADÍSTICOS (ADMINISTRADOR)
# ============================================================

@login_required
def ver_reportes(request):
    """Muestra estadísticas generales y por filtros."""
    if getattr(request.user, "rol", None) != "ADM":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    curso = request.GET.get("curso")
    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    fichas = Ficha.objects.all()
    if curso:
        fichas = fichas.filter(alumno__curso__icontains=curso)
    if fecha_inicio:
        fichas = fichas.filter(fecha_creacion__date__gte=fecha_inicio)
    if fecha_fin:
        fichas = fichas.filter(fecha_creacion__date__lte=fecha_fin)

    total_alumnos = Alumno.objects.count()
    total_fichas = Ficha.objects.count()
    fichas_abiertas = Ficha.objects.filter(estado="ABIERTA").count()
    fichas_cerradas = Ficha.objects.filter(estado="CERRADA").count()

    riesgos = Alumno.objects.values("nivel_riesgo").annotate(total=Count("id")).order_by("nivel_riesgo")
    labels_riesgo = [r["nivel_riesgo"] for r in riesgos]
    data_riesgo = [r["total"] for r in riesgos]

    fichas_estado = fichas.values("estado").annotate(total=Count("id")).order_by("estado")
    labels_fichas = [f["estado"] for f in fichas_estado]
    data_fichas = [f["total"] for f in fichas_estado]

    # Ajustar a tu modelo real (psicologo__first_name/last_name o psicologo__nombre)
    fichas_por_psico = fichas.values("psicologo__nombre").annotate(total=Count("id")).order_by("psicologo__nombre")
    labels_psico = [f.get("psicologo__nombre") or "Sin asignar" for f in fichas_por_psico]
    data_psico = [f["total"] for f in fichas_por_psico]

    cursos_disponibles = Alumno.objects.values_list("curso", flat=True).distinct().order_by("curso")

    context = {
        "labels_riesgo": labels_riesgo,
        "data_riesgo": data_riesgo,
        "labels_fichas": labels_fichas,
        "data_fichas": data_fichas,
        "labels_psico": labels_psico,
        "data_psico": data_psico,
        "cursos_disponibles": cursos_disponibles,
        "curso_seleccionado": curso,
        "fecha_inicio": fecha_inicio or "",
        "fecha_fin": fecha_fin or "",
        "total_alumnos": total_alumnos,
        "total_fichas": total_fichas,
        "fichas_abiertas": fichas_abiertas,
        "fichas_cerradas": fichas_cerradas,
    }

    return render(request, "admin/reportes_admin.html", context)
