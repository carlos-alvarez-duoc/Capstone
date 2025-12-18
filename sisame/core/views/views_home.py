# ============================================================
# MÓDULO: HOME, LOGIN Y LOGOUT PERSONALIZADOS
# ============================================================

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout


# ============================================================
# === HOME ===
# ============================================================

def home(request):
    """
    Vista principal del sistema SISAME.
    Si el usuario está autenticado, redirige a su dashboard según el rol.
    """
    if request.user.is_authenticated:
        return redirect("redirigir_por_rol")
    return render(request, "core/home.html")


# ============================================================
# === LOGIN PERSONALIZADO ===
# ============================================================

def login_personalizado(request):
    """
    Vista personalizada de inicio de sesión para SISAME.
    Redirige al dashboard correspondiente según el rol del usuario.
    """
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("redirigir_por_rol")
        else:
            messages.error(request, "Usuario o contraseña incorrectos.")
            return render(request, "core/login.html")   

    return render(request, "core/login.html")           



# ============================================================
# === LOGOUT PERSONALIZADO ===
# ============================================================

@login_required
def logout_personalizado(request):
    """
    Cierra la sesión del usuario y lo redirige al login personalizado de SISAME.
    """
    logout(request)
    messages.success(request, "Has cerrado sesión correctamente.")
    return redirect("login_personalizado")
