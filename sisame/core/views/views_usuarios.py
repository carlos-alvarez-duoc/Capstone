# ============================================================
# MÓDULO: GESTIÓN DE USUARIOS (SOLO ADMINISTRADOR)
# ============================================================

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import HttpResponseForbidden
from django.contrib.auth import get_user_model

from ..forms_usuarios import UsuarioForm


@login_required
def lista_usuarios(request):
    """Lista todos los usuarios del sistema (solo visible para ADM)."""
    if getattr(request.user, "rol", None) != "ADM":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")
    
    Usuario = get_user_model()
    usuarios = Usuario.objects.all().order_by('rol', 'email')
    return render(request, "admin/usuarios_lista.html", {"usuarios": usuarios})


@login_required
def crear_usuario(request):
    """Permite crear un nuevo usuario desde el panel SISAME."""
    if getattr(request.user, "rol", None) != "ADM":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")
    
    if request.method == "POST":
        form = UsuarioForm(request.POST, user=request.user)  
        if form.is_valid():
            form.save()
            messages.success(request, "Usuario creado correctamente.")
            return redirect("lista_usuarios")
    else:
        form = UsuarioForm(user=request.user)  
    
    return render(request, "admin/usuario_form.html", {"form": form, "titulo": "Crear Usuario"})


@login_required
def editar_usuario(request, usuario_id):
    """Permite editar un usuario existente."""
    if getattr(request.user, "rol", None) != "ADM":
        return HttpResponseForbidden("No tienes permiso para acceder a esta sección.")
    
    Usuario = get_user_model()
    usuario = get_object_or_404(Usuario, id=usuario_id)
    
    if request.method == "POST":
        form = UsuarioForm(request.POST, instance=usuario, user=request.user) 
        if form.is_valid():
            form.save()
            messages.success(request, "Usuario actualizado correctamente.")
            return redirect("lista_usuarios")
    else:
        form = UsuarioForm(instance=usuario, user=request.user)  
    
    return render(request, "admin/usuario_form.html", {"form": form, "titulo": "Editar Usuario"})
