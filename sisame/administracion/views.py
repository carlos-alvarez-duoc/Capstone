from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Usuario
from .forms import UsuarioForm


def home(request):
    return render(request, 'home.html')


# =====================================================
# === LISTAR USUARIOS ===
# =====================================================
@login_required
def usuarios_list(request):
    usuarios = Usuario.objects.all()
    return render(request, 'administracion/usuarios_list.html', {'usuarios': usuarios})


# =====================================================
# === CREAR USUARIO ===
# =====================================================
@login_required
def usuarios_create(request):
    if request.method == 'POST':
        form = UsuarioForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('administracion:usuarios_list')
    else:
        form = UsuarioForm()
    return render(request, 'administracion/usuario_form.html', {'form': form})


# =====================================================
# === EDITAR USUARIO ===
# =====================================================
@login_required
def usuarios_update(request, pk):
    usuario = get_object_or_404(Usuario, pk=pk)
    if request.method == 'POST':
        form = UsuarioForm(request.POST, instance=usuario)
        if form.is_valid():
            form.save()
            return redirect('administracion:usuarios_list')
    else:
        form = UsuarioForm(instance=usuario)
    return render(request, 'administracion/usuario_form.html', {'form': form})


# =====================================================
# === ELIMINAR USUARIO ===
# =====================================================
@login_required
def usuarios_delete(request, pk):
    usuario = get_object_or_404(Usuario, pk=pk)
    if request.method == 'POST':
        usuario.delete()
        return redirect('administracion:usuarios_list')
    return render(request, 'administracion/usuario_confirm_delete.html', {'usuario': usuario})
