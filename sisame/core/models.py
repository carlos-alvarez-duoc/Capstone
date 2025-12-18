from django.db import models
from django.conf import settings
from django.utils import timezone

from .notifications import notificar_apoderado_por_email


# ====================================================================
# === 0. NUEVO MODELO: APODERADO (Simple registro de datos) ===
# ====================================================================

class Apoderado(models.Model):
    """
    Representa el registro de datos de un apoderado (no es un usuario del sistema).
    Creado por el Docente al vincular un alumno.
    """
    RUT = models.CharField(max_length=12, unique=True, verbose_name="RUT del Apoderado")
    nombre_completo = models.CharField(max_length=200, verbose_name="Nombre Completo")
    telefono = models.CharField(max_length=20, blank=True, null=True, verbose_name="Teléfono")
    email = models.EmailField(max_length=254, blank=True, null=True, verbose_name="Correo Electrónico")
    
    # Campo para auditoría (quién lo creó)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='apoderados_registrados',
        verbose_name="Registrado por"
    )

    def __str__(self):
        return f"{self.nombre_completo} ({self.RUT})"

    class Meta:
        verbose_name = "Apoderado (Registro)"
        verbose_name_plural = "Apoderados (Registros)"


# ====================================================================
# === 1. MODELO PRINCIPAL: ALUMNO (ACTUALIZADO) ===
# ====================================================================

class Alumno(models.Model):
    """Representa a un estudiante dentro del sistema."""
    
    RUT = models.CharField(max_length=12, unique=True, verbose_name="RUT")
    nombre = models.CharField(max_length=100)
    curso = models.CharField(max_length=50)
    establecimiento = models.CharField(max_length=150)
    fecha_nacimiento = models.DateField()

    nivel_riesgo = models.CharField(
        max_length=20,
        choices=[
            ('BAJO', 'Bajo'),
            ('MEDIO', 'Medio'),
            ('ALTO', 'Alto'),
            ('CRITICO', 'Crítico'),
        ],
        default='BAJO',
        verbose_name="Nivel de Riesgo",
    )

    apoderado = models.ForeignKey(
        'Apoderado',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='alumnos_a_cargo',
        verbose_name="Apoderado Vinculado",
    )

    docentes = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        limit_choices_to={'rol': 'DOC'},
        related_name='alumnos_asignados',
        blank=True,
        verbose_name="Docentes Asignados",
    )

    ruta = models.ForeignKey(
        'Route',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='alumnos',
        verbose_name="Ruta asignada",
    )

    #  NUEVO: psicólogo a cargo del alumno (para bloqueo / auditoría rápida)
    psicologo_actual = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={'rol': 'PSI'},
        related_name='alumnos_actuales',
        verbose_name='Psicólogo actual'
    )

    def __str__(self):
        return f"{self.nombre} ({self.curso})"

    class Meta:
        verbose_name = "Alumno"
        verbose_name_plural = "Alumnos"


# ====================================================================
# === 2. GESTIÓN CLÍNICA: FICHA Y ATENCIONES ===
# ====================================================================

class Ficha(models.Model):
    """Representa la ficha clínica principal de un alumno."""
    
    ESTADO_CHOICES = [
        ('ABIERTA', 'Abierta'),
        ('EN_SEGUIMIENTO', 'En seguimiento'),
        ('CERRADA', 'Cerrada'),
    ]

    alumno = models.ForeignKey(Alumno, on_delete=models.CASCADE, related_name="fichas")
    psicologo = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        limit_choices_to={'rol': 'PSI'},
        related_name="fichas_asignadas",
        verbose_name="Psicólogo a cargo"
    )

    fecha_creacion = models.DateTimeField(auto_now_add=True)
    motivo_consulta = models.TextField()
    diagnostico = models.TextField(blank=True, null=True)
    observaciones = models.TextField(blank=True, null=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='ABIERTA')
    activo = models.BooleanField(default=True)

    cierre_motivo = models.TextField("Resumen de cierre", blank=True, null=True)
    fecha_cierre = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        # Muestra ficha con nombre del alumno, fecha y estado
        return f"{self.alumno.nombre} — {self.fecha_creacion.strftime('%d/%m/%Y')} ({self.estado})"

    def fecha_formateada(self):
        return self.fecha_creacion.strftime("%d-%m-%Y")

    # ------------------------------------------------------------------
    # LÓGICA DE NOTIFICACIONES
    # ------------------------------------------------------------------
    def save(self, *args, **kwargs):
        """
        Extiende el guardado estándar para:
        - Detectar creación de ficha.
        - Detectar cambio de estado a CERRADA.
        - Disparar notificaciones al apoderado.
        """
        es_nueva = self.pk is None
        estado_anterior = None

        if not es_nueva:
            # Estado anterior para comparar cambios
            estado_anterior = type(self).objects.get(pk=self.pk).estado

        # Si se cierra ahora y no hay fecha_cierre, la seteamos
        if (
            not es_nueva
            and estado_anterior != self.estado
            and self.estado == 'CERRADA'
            and self.fecha_cierre is None
        ):
            self.fecha_cierre = timezone.now()

        # Guardado normal
        super().save(*args, **kwargs)

        # NOTIFICACIONES
        apoderado = getattr(self.alumno, "apoderado", None)

        # Nombre legible del psicólogo
        if self.psicologo:
            if hasattr(self.psicologo, "get_full_name"):
                nombre_psicologo = self.psicologo.get_full_name()
            else:
                nombre_psicologo = str(self.psicologo)
        else:
            nombre_psicologo = "el psicólogo asignado"

        # 1) Notificación al CREAR ficha
        if es_nueva and apoderado and apoderado.email:
            asunto = f"Se ha creado una ficha para {self.alumno.nombre}"
            mensaje = (
                f"Estimado/a {apoderado.nombre_completo}:\n\n"
                f"Le informamos que se ha creado una nueva ficha psicológica para el alumno "
                f"{self.alumno.nombre} ({self.alumno.curso}) con el profesional "
                f"{nombre_psicologo}.\n\n"
                "Saludos cordiales,\n"
                "Equipo SISAME"
            )
            notificar_apoderado_por_email(apoderado, asunto, mensaje)

        # 2) Notificación al CERRAR ficha (y derivar)
        if (
            not es_nueva
            and estado_anterior != self.estado
            and self.estado == 'CERRADA'
            and apoderado
            and apoderado.email
        ):
            # Tomamos la última derivación, si existe
            ultima_derivacion = self.derivaciones.order_by('-fecha').first()
            destino = ultima_derivacion.destino if ultima_derivacion else "el estamento correspondiente"

            asunto = f"Cierre y derivación del caso de {self.alumno.nombre}"
            mensaje = (
                f"Estimado/a {apoderado.nombre_completo}:\n\n"
                f"Le informamos que la ficha psicológica del alumno {self.alumno.nombre} "
                f"ha sido CERRADA y el caso ha sido derivado a: {destino}.\n\n"
                "Saludos cordiales,\n"
                "Equipo SISAME"
            )
            notificar_apoderado_por_email(apoderado, asunto, mensaje)

    class Meta:
        verbose_name = "Ficha Clínica"
        verbose_name_plural = "Fichas Clínicas"


class Atencion(models.Model):
    """Registra una sesión o interacción individual dentro de una Ficha."""
    
    METODO_CHOICES = [
        ('PRESENCIAL', 'Presencial'),
        ('ONLINE', 'Online'),
        ('TELEFONICA', 'Telefónica'),
    ]

    ficha = models.ForeignKey(Ficha, on_delete=models.CASCADE, related_name="atenciones")
    psicologo = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name="atenciones_realizadas"
    )
    fecha = models.DateField()
    descripcion = models.TextField(verbose_name="Descripción de la sesión")
    metodo = models.CharField(max_length=20, choices=METODO_CHOICES, default='PRESENCIAL')
    notas = models.TextField(blank=True, null=True)
    plan_trabajo = models.TextField(blank=True, null=True, verbose_name="Próximo Plan de Trabajo")
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"Atención de {self.ficha.alumno.nombre} — {self.fecha.strftime('%d/%m/%Y')}"

    def fecha_formateada(self):
        return self.fecha.strftime("%d-%m-%Y")

    class Meta:
        verbose_name = "Atención Clínica"
        verbose_name_plural = "Atenciones Clínicas"


# ====================================================================
# === 3. SEGUIMIENTO DE CASO Y DOCUMENTACIÓN (Sin cambios en este bloque) ===
# ====================================================================

class Seguimiento(models.Model):
    """Registra notas, observaciones o evoluciones temporales del caso."""

    ficha = models.ForeignKey(Ficha, on_delete=models.CASCADE, related_name="seguimientos")
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Autor del seguimiento"
    )

    fecha = models.DateTimeField(auto_now_add=True)
    observacion = models.TextField()
    acciones = models.TextField(blank=True, null=True, verbose_name="Acciones tomadas")

    def __str__(self):
        return f"Seguimiento {self.fecha.date()} - {self.ficha.alumno.nombre}"

    class Meta:
        ordering = ["-fecha"]
        verbose_name = "Seguimiento de caso"
        verbose_name_plural = "Seguimientos de caso"


class Riesgo(models.Model):
    """Registra la evaluación de riesgo de un alumno en un momento dado."""
    
    NIVEL_CHOICES = [
        ('BAJO', 'Bajo'),
        ('MEDIO', 'Medio'),
        ('ALTO', 'Alto'),
        ('CRITICO', 'Crítico'),
    ]
    ficha = models.ForeignKey(Ficha, on_delete=models.CASCADE, related_name="riesgos")
    nivel = models.CharField(max_length=10, choices=NIVEL_CHOICES)
    descripcion = models.TextField(verbose_name="Detalle del Riesgo")
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"Riesgo {self.nivel} - {self.ficha.alumno.nombre}"
        
    class Meta:
        verbose_name = "Registro de Riesgo"
        verbose_name_plural = "Registros de Riesgo"


class Derivacion(models.Model):
    """Registra las derivaciones del alumno a otras instituciones o profesionales."""
    
    ficha = models.ForeignKey(Ficha, on_delete=models.CASCADE, related_name="derivaciones")
    fecha = models.DateField(auto_now_add=True)
    motivo = models.TextField()
    destino = models.CharField(max_length=150, verbose_name="Destino de la derivación")
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"Derivación de {self.ficha.alumno.nombre} a {self.destino}"

    class Meta:
        verbose_name = "Derivación"
        verbose_name_plural = "Derivaciones"


class Documento(models.Model):
    """Almacena archivos adjuntos (informes, consentimientos, etc.) relacionados con la Ficha."""
    
    ficha = models.ForeignKey(Ficha, on_delete=models.CASCADE, related_name="documentos")
    nombre = models.CharField(max_length=255)
    archivo = models.FileField(upload_to="documentos/")
    fecha_subida = models.DateTimeField(auto_now_add=True)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.nombre} ({self.ficha.alumno.nombre})"
        
    class Meta:
        verbose_name = "Documento Adjunto"
        verbose_name_plural = "Documentos Adjuntos"


# ====================================================================
# === 4. SOLICITUD DE INTERVENCIÓN (DOCENTE -> PSICÓLOGO) ===
# ====================================================================

class SolicitudIntervencion(models.Model):
    """
    Representa una solicitud de intervención psicológica para un alumno, 
    enviada por un docente.
    """
    ESTADO_SOLICITUD = [
        ('PENDIENTE', 'Pendiente de Asignación'),
        ('EN_FICHA', 'Atendida (Ficha Creada)'),
        ('DESCARTADA', 'Descartada por Psicólogo'),
    ]

    docente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        limit_choices_to={'rol': 'DOC'},
        related_name='solicitudes_enviadas',
        verbose_name="Docente Solicitante"
    )
    alumno = models.ForeignKey(
        Alumno,
        on_delete=models.CASCADE,
        related_name='solicitudes_recibidas',
        verbose_name="Alumno Afectado"
    )
    motivo_docente = models.TextField(
        verbose_name="Motivo de la Solicitud (Descripción del Docente)"
    )
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    
    estado = models.CharField(
        max_length=20,
        choices=ESTADO_SOLICITUD,
        default='PENDIENTE',
        verbose_name="Estado de la Solicitud"
    )

    # Campo para registrar qué psicólogo la está viendo o la atendió
    psicologo_asignado = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={'rol': 'PSI'},
        related_name='solicitudes_gestionadas',
        verbose_name="Psicólogo que gestiona"
    )

    def __str__(self):
        return f"Solicitud de {self.docente.get_full_name()} para {self.alumno.nombre} ({self.estado})"

    class Meta:
        ordering = ['-fecha_solicitud']
        verbose_name = "Solicitud de Intervención"
        verbose_name_plural = "Solicitudes de Intervención"


# ====================================================================
# === 5. GESTIÓN DE AGENDA ===
# ====================================================================

class Agenda(models.Model):
    """Modelo para agendar citas y sesiones de trabajo."""
    
    ESTADO_CHOICES = [
        ('PENDIENTE', 'Pendiente'),
        ('REALIZADA', 'Realizada'),
        ('CANCELADA', 'Cancelada'),
    ]

    psicologo = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="agenda_psicologo"
    )
    alumno = models.ForeignKey(
        Alumno,
        on_delete=models.CASCADE,
        related_name="agenda_alumno"
    )
    fecha = models.DateField()
    hora = models.TimeField()
    descripcion = models.TextField(blank=True, null=True, verbose_name="Detalle de la cita")
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='PENDIENTE')

    def __str__(self):
        return f"{self.alumno.nombre} — {self.fecha.strftime('%d/%m/%Y')} {self.hora.strftime('%H:%M')} ({self.estado})"

    class Meta:
        ordering = ['fecha', 'hora']
        verbose_name = "Cita"
        verbose_name_plural = "Citas"


# ====================================================================
# === 6. MAPAS Y RUTAS (ADMIN) ===
# ====================================================================

class Route(models.Model):
    """
    Rutas creadas por el ADMIN en el mapa.
    Se guardan como GeoJSON para luego ser seleccionadas al crear un Alumno.
    """
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    geojson = models.TextField(help_text="GeoJSON serializado de la geometría dibujada en el mapa")

    # opcional: quién la creó (para saber qué admin la hizo)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={'rol': 'ADM'},
        related_name='rutas_creadas',
        verbose_name="Administrador que creó la ruta"
    )
    creado_en = models.DateTimeField(auto_now_add=True)

    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Ruta"
        verbose_name_plural = "Rutas"
        ordering = ['-creado_en']

    def __str__(self):
        return self.nombre


# Notificaciones 


class Notificacion(models.Model):
    """
    Registro de notificaciones simuladas (ej: SMS).
    Sirve para demostrar el consumo de la API propia.
    """
    TIPO_CHOICES = [
        ('CREACION_FICHA', 'Creación de ficha'),
        ('CIERRE_FICHA', 'Cierre de ficha'),
    ]

    telefono = models.CharField(max_length=20)
    mensaje = models.TextField()
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.telefono} - {self.tipo} - {self.creado_en.strftime('%d/%m/%Y %H:%M')}"