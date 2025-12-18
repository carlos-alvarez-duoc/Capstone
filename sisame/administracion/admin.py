from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import Usuario, Auditoria

# Formularios personalizados para Usuario
class UsuarioCreationForm(UserCreationForm):
    class Meta:
        model = Usuario
        fields = ('email', 'nombre', 'rol')

class UsuarioChangeForm(UserChangeForm):
    class Meta:
        model = Usuario
        fields = ('email', 'nombre', 'rol', 'is_active')  

# Configuración del administrador para Usuario
@admin.register(Usuario)
class UsuarioAdmin(BaseUserAdmin):
    add_form = UsuarioCreationForm
    form = UsuarioChangeForm
    model = Usuario

    list_display = ('id', 'email', 'nombre', 'rol', 'is_active', 'is_staff')
    list_filter = ('rol', 'is_active', 'is_staff')
    search_fields = ('email', 'nombre')   # 🔎 búsqueda rápida
    ordering = ('email',)

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Información personal', {'fields': ('nombre',)}),
        ('Permisos', {'fields': ('rol', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Fechas', {'fields': ('last_login',)}),
    )
    add_fieldsets = (
        (None, {'classes': ('wide',), 'fields': ('email', 'nombre', 'rol', 'password1', 'password2')}),
    )

# Configuración del administrador para Auditoría
@admin.register(Auditoria)
class AuditoriaAdmin(admin.ModelAdmin):
    list_display = ('id', 'usuario', 'accion', 'fecha')
    readonly_fields = ('usuario', 'accion', 'detalle', 'fecha')  # 👈 todo en solo lectura

    # deshabilitar creación y edición manual
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
