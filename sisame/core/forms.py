from django import forms
from django.utils import timezone
from .models import Atencion, Ficha, Seguimiento, Agenda, Alumno
from django.contrib.auth import get_user_model



User = get_user_model()
# ====================================================================
# === FORMULARIO DE ATENCIÓN CLÍNICA ===
# ====================================================================

class AtencionForm(forms.ModelForm):
    class Meta:
        model = Atencion
        fields = [
            "ficha",
            "fecha",
            "descripcion",
            "metodo",
            "notas",
            "plan_trabajo",
        ]
        widgets = {
            "ficha": forms.Select(attrs={"class": "form-select"}),
            "fecha": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "descripcion": forms.Textarea(attrs={
                "rows": 3,
                "class": "form-control",
                "placeholder": "Describe brevemente la sesión..."
            }),
            "metodo": forms.Select(attrs={"class": "form-select"}),
            "notas": forms.Textarea(attrs={
                "rows": 3,
                "class": "form-control",
                "placeholder": "Notas adicionales del psicólogo..."
            }),
            "plan_trabajo": forms.Textarea(attrs={
                "rows": 3,
                "class": "form-control",
                "placeholder": "Plan de seguimiento o estrategias a implementar..."
            }),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

        # 🔹 Mostrar solo las fichas creadas por este psicólogo
        if user and hasattr(user, "rol") and user.rol == "PSI":
            self.fields["ficha"].queryset = Ficha.objects.filter(psicologo=user).order_by("-fecha_creacion")
        else:
            # 🔹 Mostrar todas (por ejemplo, si entra un admin)
            self.fields["ficha"].queryset = Ficha.objects.all().order_by("-fecha_creacion")

    def clean_fecha(self):
        """Valida que la fecha no sea anterior a la actual."""
        fecha = self.cleaned_data.get("fecha")
        if fecha and fecha < timezone.now().date():
            raise forms.ValidationError("La fecha no puede ser anterior a hoy.")
        return fecha


# === FORMULARIO DE FICHA CLÍNICA ===
class FichaForm(forms.ModelForm):
    class Meta:
        model = Ficha
        fields = ["alumno", "motivo_consulta", "diagnostico", "observaciones"]
        widgets = {
            "alumno": forms.Select(attrs={"class": "form-select"}),
            "motivo_consulta": forms.Textarea(attrs={
                "rows": 3,
                "class": "form-control",
                "placeholder": "Describa brevemente el motivo de la consulta..."
            }),
            "diagnostico": forms.Textarea(attrs={
                "rows": 3,
                "class": "form-control",
                "placeholder": "Diagnóstico clínico (si aplica)..."
            }),
            "observaciones": forms.Textarea(attrs={
                "rows": 3,
                "class": "form-control",
                "placeholder": "Observaciones generales del caso..."
            }),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)  # 🔹 Capturamos el usuario autenticado
        super().__init__(*args, **kwargs)

        # 🔹 Si el usuario logueado es psicólogo, mostramos todos los alumnos
        if user and hasattr(user, "rol") and user.rol == "PSI":
            self.fields["alumno"].queryset = Alumno.objects.all().order_by("nombre")
        else:
            # 🔹 Si es administrador u otro rol, también mostramos todos (puedes ajustar esto)
            self.fields["alumno"].queryset = Alumno.objects.all().order_by("nombre")


# ====================================================================
# === FORMULARIO DE SEGUIMIENTO DE CASO ===
# ====================================================================

class SeguimientoForm(forms.ModelForm):
    class Meta:
        model = Seguimiento
        fields = ['observacion']
        widgets = {
            'observacion': forms.Textarea(attrs={
                'rows': 4,
                'class': 'form-control',
                'placeholder': 'Escribe aquí las observaciones o avances del alumno...'
            }),
        }


# ====================================================================
# === FORMULARIO DE CIERRE DE FICHA ===
# ====================================================================

class CierreFichaForm(forms.ModelForm):
    # === BLOQUES VISIBLES PARA EL PSICÓLOGO ===
    motivo_principal = forms.CharField(
        label="Motivo principal del cierre",
        required=False,
        widget=forms.Textarea(attrs={
            "rows": 2,
            "class": "form-control",
            "placeholder": "Describe el motivo principal del cierre..."
        })
    )
    intervenciones = forms.CharField(
        label="Intervenciones / acciones realizadas",
        required=False,
        widget=forms.Textarea(attrs={
            "rows": 2,
            "class": "form-control",
            "placeholder": "Qué se trabajó, sesiones, actividades, etc."
        })
    )
    indicaciones = forms.CharField(
        label="Indicaciones / derivación / observaciones finales",
        required=False,
        widget=forms.Textarea(attrs={
            "rows": 2,
            "class": "form-control",
            "placeholder": "Indicaciones al apoderado, próxima atención externa, etc."
        })
    )

    # === MAPA (CAPTURA EN BASE64) ===
    mapa_base64 = forms.CharField(
        required=False,
        widget=forms.HiddenInput(),
        help_text="Captura del mapa en formato Base64 para incluir en el PDF."
    )

    class Meta:
        model = Ficha
        fields = ["cierre_motivo"]
        widgets = {
            "cierre_motivo": forms.Textarea(attrs={
                "rows": 3,
                "class": "form-control",
                "placeholder": "Se generará automáticamente con las secciones de arriba."
            }),
        }

    # === PROCESAMIENTO DEL FORMULARIO ===
    def clean(self):
        """Combina las tres secciones en un solo texto estructurado."""
        data = super().clean()
        mp = (data.get("motivo_principal") or "").strip()
        it = (data.get("intervenciones") or "").strip()
        ind = (data.get("indicaciones") or "").strip()

        partes = []
        if mp:
            partes.append(" Motivo principal:\n" + mp)
        if it:
            partes.append(" Intervenciones realizadas:\n" + it)
        if ind:
            partes.append(" Indicaciones / derivación:\n" + ind)

        # Si hay contenido en alguno, se arma el texto estructurado
        if partes:
            data["cierre_motivo"] = "\n\n".join(partes)
        else:
            data["cierre_motivo"] = (
                data.get("cierre_motivo")
                or "Caso cerrado por el psicólogo."
            )

        return data

    def get_mapa_base64(self):
        """Devuelve la imagen base64 del mapa si se capturó."""
        return self.cleaned_data.get("mapa_base64", None)



# ====================================================================
# === FORMULARIO DE AGENDA (CITAS) ===
# ====================================================================

class AgendaForm(forms.ModelForm):
    class Meta:
        model = Agenda
        fields = ['alumno', 'fecha', 'hora', 'descripcion', 'estado']
        widgets = {
            'alumno': forms.Select(attrs={'class': 'form-select'}),
            'fecha': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'hora': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'descripcion': forms.Textarea(attrs={
                'rows': 3,
                'class': 'form-control',
                'placeholder': 'Motivo o tema de la cita...'
            }),
            'estado': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        # 🔹 Mostrar todos los alumnos (ya que un psicólogo puede crear cita con cualquiera)
        self.fields['alumno'].queryset = Alumno.objects.all().order_by('nombre')

    def clean_fecha(self):
        fecha = self.cleaned_data.get('fecha')
        if fecha and fecha < timezone.now().date():
            raise forms.ValidationError("No puedes agendar una cita en una fecha pasada.")
        return fecha


# ====================================================================
# === FORMULARIO DE ALUMNO ===
# ====================================================================

class AlumnoForm(forms.ModelForm):
    docente = forms.ModelChoiceField(
        queryset=User.objects.filter(rol='DOC'),
        required=False,
        label="Docente Asignado",
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = Alumno
        fields = [
            'RUT',
            'nombre',
            'curso',
            'establecimiento',
            'fecha_nacimiento',
            'nivel_riesgo',
            'apoderado',
            'docente',
        ]
        widgets = {
            'RUT': forms.TextInput(attrs={'class': 'form-control'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'curso': forms.TextInput(attrs={'class': 'form-control'}),
            'establecimiento': forms.TextInput(attrs={'class': 'form-control'}),
            'fecha_nacimiento': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'nivel_riesgo': forms.Select(attrs={'class': 'form-select'}),
            'apoderado': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            first_doc = self.instance.docentes.first()
            if first_doc:
                self.fields['docente'].initial = first_doc.pk

    def save(self, commit=True):
        instance = super().save(commit=commit)
        docente = self.cleaned_data.get('docente')

        if commit:
            if docente:
                instance.docentes.set([docente])
            else:
                instance.docentes.clear()
        else:
            self._docente_to_set = docente
        return instance

    def save_m2m(self):
        super().save_m2m()
        docente = getattr(self, '_docente_to_set', None)
        if docente:
            self.instance.docentes.set([docente])
        else:
            self.instance.docentes.clear()
