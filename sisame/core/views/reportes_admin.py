from datetime import datetime
from io import BytesIO

from django.http import FileResponse, HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle,
    Paragraph, Spacer
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from ..models import Alumno, Ficha


# ============================================================
# ENCABEZADO DEL PDF (SE RENDERIZA EN CADA PÁGINA)
# ============================================================

def admin_header(canvas, doc):
    """
    Dibuja el encabezado superior del PDF:
    - Barra azul
    - Título del sistema
    - Fecha de generación
    - Número de página
    """
    page_width, page_height = letter

    # Barra superior
    canvas.setFillColor(colors.HexColor("#004b87"))
    canvas.rect(0, page_height - 60, page_width, 40, fill=1, stroke=0)

    # Título principal
    canvas.setFont("Helvetica-Bold", 16)
    canvas.setFillColor(colors.white)
    canvas.drawString(40, page_height - 45, "SISAME - Reporte de Alumno")

    # Fecha actual
    fecha_actual = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    canvas.setFont("Helvetica", 9)
    canvas.drawString(page_width - 170, page_height - 45, f"Generado: {fecha_actual}")

    # Número de página inferior
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.gray)
    canvas.drawCentredString(page_width / 2, 30, f"Página {canvas.getPageNumber()}")


# ============================================================
# FUNCIÓN PRINCIPAL: GENERAR PDF PARA EL ADMINISTRADOR
# ============================================================

@login_required
def reporte_alumno_admin_pdf(request, alumno_id):
    """
    Genera un PDF para el administrador que contiene:
    1. Datos del alumno
    2. Datos del apoderado
    3. Última ficha clínica registrada

    Solo accesible por usuarios con rol ADM.
    """

    # Validación de permisos
    if getattr(request.user, "rol", None) != "ADM":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    # Buscar el alumno
    alumno = get_object_or_404(
        Alumno.objects.select_related("apoderado"),
        id=alumno_id
    )

    # Obtener última ficha clínica del alumno
    ficha = (
        Ficha.objects.filter(alumno=alumno)
        .select_related("psicologo")
        .order_by("-fecha_creacion")
        .first()
    )

    # Preparación del PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        topMargin=70,
        bottomMargin=40,
        leftMargin=40,
        rightMargin=40,
    )

    styles = getSampleStyleSheet()
    elements = []

    # === Estilos personalizados ===
    header_style = ParagraphStyle(
        name="SectionTitle",
        fontSize=12,
        textColor=colors.HexColor("#004b87"),
        fontName="Helvetica-Bold",
        spaceAfter=10,
    )

    # ============================================================
    # 1. DATOS DEL ALUMNO
    # ============================================================

    elements.append(Paragraph("Datos del Alumno", header_style))

    data_alumno = [
        ["Nombre:", alumno.nombre, "Curso:", alumno.curso],
        ["RUT:", alumno.RUT, "Riesgo:", alumno.nivel_riesgo],
        ["Establecimiento:", alumno.establecimiento, "", ""],
        ["Fecha Nacimiento:", alumno.fecha_nacimiento.strftime("%d/%m/%Y"), "", ""],
    ]

    table_alumno = Table(
        data_alumno,
        colWidths=[1.4 * inch, 2.2 * inch, 1.2 * inch, 2.0 * inch]
    )
    table_alumno.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f0f8ff")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f0f8ff")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
    ]))

    elements.append(table_alumno)
    elements.append(Spacer(1, 15))

    # ============================================================
    # 2. DATOS DEL APODERADO
    # ============================================================

    elements.append(Paragraph("Datos del Apoderado", header_style))

    if alumno.apoderado:
        ap = alumno.apoderado
        data_ap = [
            ["Nombre:", ap.nombre_completo],
            ["RUT:", ap.RUT],
            ["Teléfono:", ap.telefono or "—"],
            ["Correo:", ap.email or "—"],
        ]
    else:
        data_ap = [["Sin apoderado asignado", ""]]

    table_ap = Table(data_ap, colWidths=[1.4 * inch, 5.2 * inch])
    table_ap.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f0f8ff")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
    ]))

    elements.append(table_ap)
    elements.append(Spacer(1, 15))

    # ============================================================
    # 3. ÚLTIMA FICHA CLÍNICA
    # ============================================================

    elements.append(Paragraph("Última Ficha Clínica Registrada", header_style))

    if not ficha:
        elements.append(Paragraph(
            "Este alumno no tiene fichas clínicas registradas.",
            styles["Normal"]
        ))
    else:
        # Nombre del psicólogo
        if ficha.psicologo:
            psi = f"{ficha.psicologo.first_name} {ficha.psicologo.last_name}".strip()
            if not psi:
                psi = ficha.psicologo.email
        else:
            psi = "—"

        data_ficha = [
            ["Fecha de creación:", ficha.fecha_creacion.strftime("%d/%m/%Y")],
            ["Estado:", ficha.estado],
            ["Psicólogo/a:", psi],
            ["Motivo de Consulta:", ficha.motivo_consulta or "—"],
            ["Diagnóstico:", ficha.diagnostico or "—"],
            ["Observaciones:", ficha.observaciones or "—"],
        ]

        table_ficha = Table(data_ficha, colWidths=[1.7 * inch, 5.1 * inch])
        table_ficha.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f0f8ff")),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ]))

        elements.append(table_ficha)

    # ============================================================
    # 4. GENERAR PDF
    # ============================================================

    doc.build(elements, onFirstPage=admin_header, onLaterPages=admin_header)

    buffer.seek(0)
    filename = f"reporte_alumno_{alumno.nombre.replace(' ', '_')}.pdf"

    return FileResponse(buffer, as_attachment=True, filename=filename)
