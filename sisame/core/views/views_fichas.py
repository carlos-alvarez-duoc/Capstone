import io
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from xhtml2pdf import pisa
from django.db.models import Q
from ..forms import AtencionForm, CierreFichaForm, FichaForm, SeguimientoForm
from ..models import Derivacion, Ficha, Riesgo, Route, SolicitudIntervencion
from ..notifications import consumir_api_notificacion, enviar_correo_cierre_con_pdf


# ====================================================================
# === 0. MÓDULO SOLICITUDES (PSICÓLOGO)
# ====================================================================

@login_required
def solicitudes_pendientes(request):
    """
    Lista solicitudes de intervención en estado PENDIENTE, visibles solo para:
    - Psicólogo sin asignación previa del alumno.
    - Psicólogo que ya está a cargo del alumno (psicologo_actual).
    """
    if getattr(request.user, "rol", None) != "PSI":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    solicitudes_qs = (
        SolicitudIntervencion.objects
        .filter(estado="PENDIENTE")
        .select_related("alumno__apoderado", "alumno__psicologo_actual", "docente")
    )

    solicitudes_qs = solicitudes_qs.filter(
        Q(alumno__psicologo_actual__isnull=True) |
        Q(alumno__psicologo_actual=request.user)
    ).order_by("fecha_solicitud")

    context = {
        "solicitudes": solicitudes_qs,
        "total_pendientes": solicitudes_qs.count(),
        "titulo": "Solicitudes de Intervención Pendientes",
    }
    return render(request, "psicologo/solicitudes_pendientes.html", context)


# -----------------------------
# LISTAR FICHAS
# -----------------------------
@login_required
def lista_fichas(request):
    """Lista todas las fichas clínicas (solo lectura)."""
    fichas = Ficha.objects.select_related('alumno', 'psicologo').order_by('-fecha_creacion')
    return render(request, 'psicologo/lista_fichas.html', {'fichas': fichas})


# -----------------------------
# CREAR FICHA
# -----------------------------
@login_required
def crear_ficha(request):
    """
    Crea una ficha clínica (con precarga opcional desde una solicitud).
    Además:
    - Asigna el psicólogo actual del alumno (psicologo_actual).
    - Impide que un psicólogo tome un alumno que ya está a cargo de otro.
    """
    if getattr(request.user, "rol", None) != "PSI":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")

    solicitud_id = request.GET.get("solicitud_id")
    initial_data = {}
    solicitud = None

    if solicitud_id:
        solicitud = get_object_or_404(SolicitudIntervencion, id=solicitud_id)
        alumno = solicitud.alumno

        if alumno.psicologo_actual and alumno.psicologo_actual != request.user:
            messages.error(
                request,
                f"El alumno {alumno.nombre} ya está asignado al psicólogo "
                f"{alumno.psicologo_actual.get_full_name() or alumno.psicologo_actual.email}.",
            )
            return redirect("lista_fichas")

        initial_data["alumno"] = alumno.id
        initial_data["motivo_consulta"] = (
            f"SOLICITUD DOCENTE ({solicitud.docente.nombre}, "
            f"{solicitud.fecha_solicitud.date()}): {solicitud.motivo_docente}"
        )

    if request.method == "POST":
        form = FichaForm(request.POST, user=request.user)
        if form.is_valid():
            ficha = form.save(commit=False)
            ficha.psicologo = request.user

            alumno = ficha.alumno 

            # Doble chequeo por seguridad
            if alumno.psicologo_actual and alumno.psicologo_actual != request.user:
                messages.error(
                    request,
                    f"El alumno {alumno.nombre} ya está asignado al psicólogo "
                    f"{alumno.psicologo_actual.get_full_name() or alumno.psicologo_actual.email}.",
                )
                return redirect("lista_fichas")

            ficha.save()

            # Marcar psicólogo actual del alumno
            if alumno.psicologo_actual != request.user:
                alumno.psicologo_actual = request.user
                alumno.save(update_fields=["psicologo_actual"])

            # Actualizar la solicitud (si existe)
            if solicitud_id and solicitud:
                solicitud.estado = "EN_FICHA"
                solicitud.psicologo_asignado = request.user
                solicitud.save(update_fields=["estado", "psicologo_asignado"])

            # ==========================================
            # CONSUMO DE API PROPIA: creación de ficha
            # ==========================================
            apoderado = getattr(alumno, "apoderado", None)
            if apoderado:
                texto_api = (
                    f"Se ha creado una ficha psicológica para el alumno "
                    f"{alumno.nombre} ({alumno.curso}) en SISAME."
                )
                consumir_api_notificacion(
                    apoderado,
                    texto_api,
                    tipo="CREACION_FICHA",
                )

            messages.success(request, "Ficha creada correctamente.")
            return redirect("lista_fichas")
        else:
            print("Errores en formulario:", form.errors.as_json())
    else:
        form = FichaForm(initial=initial_data, user=request.user)

    return render(request, "psicologo/crear_ficha.html", {"form": form})



# -----------------------------
# DETALLE DE FICHA
# -----------------------------

@login_required
def detalle_ficha(request, id):
    """Muestra el detalle de una ficha clínica."""
    ficha = get_object_or_404(Ficha.objects.select_related('alumno', 'psicologo'), id=id)
    return render(request, 'psicologo/detalle_ficha.html', {'ficha': ficha})


# -----------------------------
# EDITAR FICHA
# -----------------------------
@login_required
def editar_ficha(request, id):
    """Edita los campos principales de una ficha existente."""
    ficha = get_object_or_404(Ficha, id=id)

    if request.method == 'POST':
        form = FichaForm(request.POST, instance=ficha, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Ficha actualizada correctamente.')
            return redirect('lista_fichas')
    else:
        form = FichaForm(instance=ficha, user=request.user)

    return render(request, 'psicologo/editar_ficha.html', {'form': form, 'ficha': ficha})


# ====================================================================
# === 4. ATENCIONES, RIESGOS, SEGUIMIENTOS (PSICÓLOGO)
# ====================================================================

@login_required
def crear_atencion(request):
    """Crea una atención vinculada a una ficha específica."""
    ficha_id = request.GET.get('ficha')
    ficha = get_object_or_404(Ficha, id=ficha_id) if ficha_id else None
    initial_data = {'ficha': ficha.id} if ficha else {}

    if request.method == 'POST':
        form = AtencionForm(request.POST, user=request.user)
        if form.is_valid():
            atencion = form.save(commit=False)
            atencion.psicologo = request.user
            atencion.save()
            messages.success(request, 'Atención registrada correctamente.')
            return redirect('detalle_ficha', id=atencion.ficha.id)
        messages.error(request, 'Hubo un error al validar el formulario. Revisa los campos marcados.')
    else:
        form = AtencionForm(initial=initial_data, user=request.user)

    return render(request, 'psicologo/crear_atencion.html', {'form': form, 'ficha': ficha})


@login_required
def agregar_riesgo(request, id):
    """Agrega o actualiza el riesgo activo de una ficha."""
    ficha = get_object_or_404(Ficha, id=id)

    if request.method == 'POST':
        nivel = request.POST.get('nivel')
        descripcion = request.POST.get('descripcion')

        Riesgo.objects.filter(ficha=ficha, activo=True).update(activo=False)
        Riesgo.objects.create(
            ficha=ficha,
            nivel=nivel,
            descripcion=descripcion,
            activo=True,
        )

        if hasattr(ficha, 'alumno'):
            ficha.alumno.nivel_riesgo = nivel
            ficha.alumno.save(update_fields=['nivel_riesgo'])

        return redirect('detalle_ficha', id=ficha.id)

    return render(request, 'psicologo/agregar_riesgo.html', {'ficha': ficha})


@login_required
def agregar_seguimiento(request, ficha_id):
    """Agrega un nuevo seguimiento a una ficha existente."""
    ficha = get_object_or_404(Ficha, id=ficha_id)

    if request.method == 'POST':
        form = SeguimientoForm(request.POST)
        if form.is_valid():
            seguimiento = form.save(commit=False)
            seguimiento.ficha = ficha
            seguimiento.autor = request.user
            seguimiento.save()
            messages.success(request, 'Seguimiento registrado correctamente.')
            return redirect('detalle_ficha', id=ficha.id)
    else:
        form = SeguimientoForm()

    return render(request, 'psicologo/agregar_seguimiento.html', {'form': form, 'ficha': ficha})


@login_required
def cerrar_ficha(request, ficha_id):
    """Cierra una ficha y gestiona derivación opcional."""
    ficha = get_object_or_404(Ficha, id=ficha_id)

    if getattr(request.user, 'rol', None) not in ['PSI', 'ADM']:
        return render(request, '403.html', status=403)

    rutas_disponibles = Route.objects.filter(activo=True).order_by('nombre')

    if request.method == 'POST':
        form = CierreFichaForm(request.POST, instance=ficha)

        if form.is_valid():
            ficha = form.save(commit=False)
            ficha.estado = 'CERRADA'
            ficha.fecha_cierre = timezone.now()
            ficha.save()

            ruta_id = request.POST.get('ruta_derivacion')
            if ruta_id:
                try:
                    ruta = Route.objects.get(id=ruta_id)
                    Derivacion.objects.create(
                        ficha=ficha,
                        motivo=ficha.cierre_motivo[:200],
                        destino=ruta.nombre,
                        activo=True,
                    )
                except Route.DoesNotExist:
                    ruta = None
            else:
                ruta = None

            # ==========================================
            # CONSUMO DE API PROPIA: cierre de ficha
            # ==========================================
            apoderado = getattr(ficha.alumno, "apoderado", None)
            if apoderado:
                texto_api = (
                    f"La ficha psicológica del alumno {ficha.alumno.nombre} "
                    f"ha sido CERRADA en SISAME."
                )
                consumir_api_notificacion(
                    apoderado,
                    texto_api,
                    tipo="CIERRE_FICHA",
                )

            # Guardar mapa en sesión para el PDF
            mapa_base64 = form.get_mapa_base64()
            request.session[f'mapa_cierre_{ficha.id}'] = mapa_base64

            detalle_url = reverse('detalle_ficha', kwargs={'id': ficha.id})
            return redirect(f'{detalle_url}?pdf=1')

        return render(
            request,
            'psicologo/ficha_cerrar.html',
            {'ficha': ficha, 'rutas': rutas_disponibles, 'form': form},
        )
    else:
        form = CierreFichaForm(instance=ficha)

    return render(
        request,
        'psicologo/ficha_cerrar.html',
        {'ficha': ficha, 'rutas': rutas_disponibles, 'form': form},
    )


@login_required
def ficha_cerrar_pdf(request, ficha_id):
    """
    Genera el PDF del cierre de ficha, ENVÍA ese PDF al apoderado
    por correo y registra la notificación en la API propia.
    """
    ficha = get_object_or_404(
        Ficha.objects.select_related('alumno', 'psicologo'),
        id=ficha_id,
    )

    atenciones = ficha.atenciones.all().order_by('fecha', 'id')
    seguimientos = ficha.seguimientos.all().order_by('-fecha')
    riesgos = ficha.riesgos.filter(activo=True).order_by('-id')

    mapa_base64 = request.session.pop(f'mapa_cierre_{ficha.id}', None)
    ruta = ficha.derivaciones.last() if hasattr(ficha, 'derivaciones') else None

    # Render HTML
    html_string = render_to_string(
        'psicologo/ficha_cerrar_pdf.html',
        {
            'ficha': ficha,
            'alumno': ficha.alumno,
            'psicologo': ficha.psicologo,
            'atenciones': atenciones,
            'seguimientos': seguimientos,
            'riesgos': riesgos,
            'ruta': ruta,
            'cierre_texto': ficha.cierre_motivo,
            'mapa_base64': mapa_base64,
            'titulo': 'SISAME - Cierre de Ficha Clínica',
        },
    )

    # Generar PDF en memoria
    pdf_buffer = io.BytesIO()
    pisa_status = pisa.CreatePDF(html_string, dest=pdf_buffer)

    if pisa_status.err:
        return HttpResponse(html_string)

    pdf_buffer.seek(0)

    # ======================================
    # ENVÍO DEL PDF AL APODERADO (CORREO)
    # + CONSUMO DE API PROPIA (CIERRE_FICHA)
    # ======================================
    apoderado = ficha.alumno.apoderado

    if apoderado:
        # 1) Correo con PDF adjunto (si tiene email)
        if apoderado.email:
            asunto = f"Cierre y derivación del caso de {ficha.alumno.nombre}"
            mensaje = (
                f"Estimado/a {apoderado.nombre_completo}:\n\n"
                f"Le informamos que la ficha psicológica del alumno {ficha.alumno.nombre} "
                f"ha sido CERRADA.\n\n"
                f"Se adjunta el informe detallado en formato PDF.\n\n"
                f"Saludos cordiales,\nEquipo SISAME"
            )

            enviar_correo_cierre_con_pdf(
                apoderado,
                asunto,
                mensaje,
                pdf_buffer,
                nombre_pdf=f"cierre_ficha_{ficha.id}.pdf",
            )

        # 2) CONSUMO DE API PROPIA: notificación de cierre
        texto_api = (
            f"La ficha psicológica del alumno {ficha.alumno.nombre} "
            f"ha sido CERRADA en SISAME."
        )
        consumir_api_notificacion(
            apoderado,
            texto_api,
            tipo="CIERRE_FICHA",
        )

    # DESCARGA NORMAL DEL NAVEGADOR
    pdf_buffer.seek(0)
    response = HttpResponse(pdf_buffer.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="cierre_ficha_{ficha.id}.pdf"'
    return response

