from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models

class UsuarioManager(BaseUserManager):
    def create_user(self, email, nombre, rol, password=None, **extra_fields):
        if not email:
            raise ValueError("El usuario debe tener un correo electrónico")
        email = self.normalize_email(email)
        user = self.model(email=email, nombre=nombre, rol=rol, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, nombre, rol, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, nombre, rol, password, **extra_fields)


class Rol(models.TextChoices):
    PSICOLOGO = "PSI", "Psicólogo"
    DOCENTE = "DOC", "Docente"
    ADMIN = "ADM", "Administrador"


class Usuario(AbstractUser):
    username = None  # eliminamos el campo username
    nombre = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    rol = models.CharField(max_length=20, choices=Rol.choices)
    activo = models.BooleanField(default=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['nombre', 'rol']

    objects = UsuarioManager()  #  usamos nuestro manager

    def __str__(self):
        #  Muestra nombre y rol legible en lugar del código
        if self.nombre:
            return f"{self.nombre} ({self.get_rol_display()})"
        return f"{self.email} ({self.get_rol_display()})"


class Auditoria(models.Model):
    usuario = models.CharField(max_length=150, null=True, blank=True)
    accion = models.CharField(max_length=255)
    detalle = models.TextField()
    fecha = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.accion} - {self.fecha}"
