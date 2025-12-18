import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone

from ..models import Notificacion


@csrf_exempt
def api_registrar_notificacion(request):
    """
    API propia:
    Espera POST con JSON:
    {
        "telefono": "+56912345678",
        "mensaje": "texto",
        "tipo": "CREACION_FICHA" o "CIERRE_FICHA"
    }
    """
    if request.method != "POST":
        return JsonResponse({"detail": "Método no permitido. Usa POST."}, status=405)

    try:
        data = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"detail": "JSON inválido"}, status=400)

    telefono = data.get("telefono")
    mensaje = data.get("mensaje")
    tipo = data.get("tipo", "CREACION_FICHA")

    if not telefono or not mensaje:
        return JsonResponse(
            {"detail": "Los campos 'telefono' y 'mensaje' son obligatorios."},
            status=400,
        )

    noti = Notificacion.objects.create(
        telefono=telefono,
        mensaje=mensaje,
        tipo=tipo,
        creado_en=timezone.now(),
    )

    print(f"[API NOTIFICACION] {telefono} ({tipo}): {mensaje}")

    return JsonResponse(
        {
            "status": "ok",
            "id": noti.id,
            "telefono": noti.telefono,
            "tipo": noti.tipo,
        },
        status=201,
    )
