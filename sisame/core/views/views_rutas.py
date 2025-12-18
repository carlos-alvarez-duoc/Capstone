import json
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponseBadRequest
from django.contrib.auth.decorators import login_required
from core.models import Route


# ============================================================
# === ROLES ==================================================
# ============================================================

def es_admin(user):
    return getattr(user, 'rol', '') == 'ADM' or user.is_staff


def es_psicologo(user):
    return getattr(user, 'rol', '') == 'PSI'


# ============================================================
# === VISTA PRINCIPAL (SOLO ADMIN) ===========================
# ============================================================

@login_required
def mapa_rutas(request):
    """
    Pantalla del ADMIN para crear / editar / borrar rutas en el mapa.
    El PSI NO entra aquí (PSI solo lee por JSON).
    """
    if not es_admin(request.user):
        return HttpResponseBadRequest("No autorizado")

    rutas = Route.objects.filter(activo=True).order_by('-creado_en')
    return render(request, "admin/mapa_rutas.html", {
        "rutas": rutas,
    })


# ============================================================
# === CREAR RUTA =============================================
# ============================================================

@login_required
def guardar_ruta(request):
    if not es_admin(request.user):
        return HttpResponseBadRequest("No autorizado")
    if request.method != "POST":
        return HttpResponseBadRequest("Método inválido")

    try:
        data = json.loads(request.body)

        nombre = data.get("nombre") or "Ruta sin nombre"
        descripcion = data.get("descripcion") or ""
        geojson_data = data.get("geojson")
        direccion = data.get("direccion") or ""
        alumno_id = data.get("alumno_id")  # ← AQUI

        if not geojson_data:
            return JsonResponse({"ok": False, "error": "Falta el GeoJSON"}, status=400)

        ruta = Route.objects.create(
            nombre=nombre,
            descripcion=descripcion if descripcion else direccion,
            geojson=json.dumps(geojson_data),
            creado_por=request.user,
            activo=True,
        )

        # SI SE ENVIÓ alumno_id → ASIGNAMOS LA RUTA AL ALUMNO
        if alumno_id:
            try:
                alumno = Alumno.objects.get(pk=alumno_id)
                alumno.ruta = ruta
                alumno.save(update_fields=["ruta"])
            except Alumno.DoesNotExist:
                pass

        return JsonResponse({
            "ok": True,
            "id": ruta.id,
            "nombre": ruta.nombre,
            "descripcion": ruta.descripcion,
            "geojson": ruta.geojson,
        })
    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=400)


# ============================================================
# === ACTUALIZAR RUTA ========================================
# ============================================================

@login_required
def actualizar_ruta(request, ruta_id):
    """
    Actualiza una ruta existente (nombre, descripción, geojson).
    """
    if not es_admin(request.user):
        return HttpResponseBadRequest("No autorizado")
    if request.method != "POST":
        return HttpResponseBadRequest("Método inválido")

    ruta = get_object_or_404(Route, pk=ruta_id, activo=True)

    try:
        data = json.loads(request.body)

        nombre = data.get("nombre") or ruta.nombre
        descripcion = data.get("descripcion") or ruta.descripcion
        geojson_data = data.get("geojson")

        ruta.nombre = nombre
        ruta.descripcion = descripcion

        if geojson_data:
            ruta.geojson = json.dumps(geojson_data)

        ruta.save()

        return JsonResponse({"ok": True})
    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=400)


# ============================================================
# === ELIMINAR RUTA ==========================================
# ============================================================

@login_required
def eliminar_ruta(request, ruta_id):
    """
    Elimina (o desactiva) una ruta creada por el admin.
    """
    if not es_admin(request.user):
        return HttpResponseBadRequest("No autorizado")
    if request.method != "POST":
        return HttpResponseBadRequest("Método inválido")

    ruta = get_object_or_404(Route, pk=ruta_id)
    # si quieres borrado lógico:
    # ruta.activo = False
    # ruta.save()
    ruta.delete()

    return JsonResponse({"ok": True})


# ============================================================
# === LISTAR RUTAS (ADM y PSI) ===============================
# ============================================================

@login_required
def listar_rutas(request):
    """
    Devuelve las rutas activas en JSON.
    - ADMIN: las crea, edita, borra (en el front)
    - PSI: las usa para asignarlas
    """
    if not (es_admin(request.user) or es_psicologo(request.user)):
        return HttpResponseBadRequest("No autorizado")

    rutas = Route.objects.filter(activo=True).order_by("nombre")
    data = []
    for r in rutas:
        data.append({
            "id": r.id,
            "nombre": r.nombre,
            "descripcion": r.descripcion,
            "geojson": r.geojson,
        })

    return JsonResponse({"ok": True, "rutas": data})
