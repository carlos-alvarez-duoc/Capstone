import requests
from django.core.mail import send_mail, EmailMessage
from django.conf import settings




# ============================================================
# 1) NOTIFICACIÓN SIMPLE (FICHA CREADA)
# ============================================================
def notificar_apoderado_por_email(apoderado, asunto, mensaje):
    """
    Envía un correo al apoderado si tiene email.
    Para casos simples donde NO hay PDF adjunto.
    """
    email = getattr(apoderado, "email", None)
    if not email:
        return

    send_mail(
        subject=asunto,
        message=mensaje,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
        fail_silently=False,
    )


# ============================================================
# 2) NOTIFICACIÓN CON PDF ADJUNTO (FICHA CERRADA)
# ============================================================
def enviar_correo_cierre_con_pdf(apoderado, asunto, mensaje, pdf_buffer, nombre_pdf):
    """
    Envía al apoderado un correo de cierre con el PDF adjunto.

    Parámetros:
      - apoderado: instancia de Apoderado (con atributo .email)
      - asunto: texto del asunto del correo
      - mensaje: cuerpo del correo (texto plano)
      - pdf_buffer: io.BytesIO con el PDF ya generado
      - nombre_pdf: nombre de archivo que verá el apoderado (str)
    """
    if not apoderado or not apoderado.email:
        return 

    email = EmailMessage(
        subject=asunto,
        body=mensaje,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[apoderado.email],
    )

    email.attach(nombre_pdf, pdf_buffer.getvalue(), "application/pdf")

    email.send(fail_silently=False)

# Cosumo de API REST 


def consumir_api_notificacion(apoderado, mensaje, tipo):
    """
    Cliente de la API propia.
    Llama vía HTTP a /api/notificaciones/ enviando JSON.
    Esto es lo que demuestra el CONSUMO de API.
    """
    telefono = getattr(apoderado, "telefono", None)
    if not apoderado or not telefono:
        print("[API NOTIFICACION] Apoderado sin teléfono. No se envía.")
        return

    # URL de la API (en local)
    base_url = getattr(settings, "NOTIFICACIONES_API_URL", "http://127.0.0.1:8000")
    url = f"{base_url}/api/notificaciones/"

    payload = {
        "telefono": telefono,
        "mensaje": mensaje,
        "tipo": tipo,
    }

    try:
        response = requests.post(url, json=payload, timeout=5)
        print(
            f"[CLIENTE API] Enviada notificación a {telefono}. "
            f"Status: {response.status_code} Respuesta: {response.text}"
        )
    except Exception as e:
        print("[CLIENTE API] Error al llamar a la API de notificaciones:", e)