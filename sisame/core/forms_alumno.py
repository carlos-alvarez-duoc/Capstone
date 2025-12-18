# core/forms_alumno.py
from django import forms
from django.contrib.auth import get_user_model
from .models import Alumno

# tu modelo de usuario personalizado (administracion.Usuario)
Usuario = get_user_model()


class AlumnoForm(forms.ModelForm):
    """
    Formulario para crear/editar alumnos (USADO POR ADMINISTRADOR).
    El administrador gestiona la asignación del Docente, pero NO la del Apoderado.
    """

    docente = forms.ModelChoiceField(
        queryset=Usuario.objects.filter(rol='DOC'), 
        required=False,
        label="Docente asignado",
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
            #  CAMPO ELIMINADO: 'apoderado',
        ]
        widgets = {
            'RUT': forms.TextInput(attrs={'class': 'form-control'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'curso': forms.TextInput(attrs={'class': 'form-control'}),
            'establecimiento': forms.TextInput(attrs={'class': 'form-control'}),
            'fecha_nacimiento': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'}
            ),
            'nivel_riesgo': forms.Select(attrs={'class': 'form-select'}),
            #  WIDGET ELIMINADO: 'apoderado': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Si estoy EDITANDO un alumno y ese alumno ya tiene un docente en el M2M,
        # dejamos seleccionado ese docente en el <select>
        if self.instance.pk:
            first_docente = self.instance.docentes.first()
            if first_docente:
                self.fields['docente'].initial = first_docente.pk

    def save(self, commit=True):
        """
        Guardamos el alumno normal y NOS GUARDAMOS el docente elegido
        para aplicarlo al M2M después.
        """
        alumno = super().save(commit=commit)

        # guardamos en el form quién fue el docente elegido
        self._docente_elegido = self.cleaned_data.get('docente')

        # si ya estamos guardando de una, aplicamos también el M2M
        if commit:
            if self._docente_elegido:
                alumno.docentes.set([self._docente_elegido])
            else:
                alumno.docentes.clear()

        return alumno

    def save_m2m(self):
        """
        Esto lo llama la vista si hizo form.save(commit=False).
        Aquí aseguramos que el M2M quede igual que el <select>.
        """
        super().save_m2m()
        alumno = self.instance
        docente = getattr(self, '_docente_elegido', None)
        if docente:
            alumno.docentes.set([docente])
        else:
            alumno.docentes.clear()


# ====================================================================
# === FORMULARIO DE SOLICITUD DE ALUMNO POR DOCENTE (Debe estar aquí) ===
# ====================================================================

class AlumnoSolicitudDocenteForm(forms.ModelForm):
    """
    Formulario minimalista usado por el Docente para ingresar
    los datos esenciales de un alumno y solicitar su creación/revisión.
    """
    class Meta:
        model = Alumno
        fields = [
            'RUT',
            'nombre',
            'curso',
            'establecimiento',
            'fecha_nacimiento',
        ]
        widgets = {
            'RUT': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 12345678-K'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre completo del alumno'}),
            'curso': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 6° Básico A'}),
            'establecimiento': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del establecimiento'}),
            'fecha_nacimiento': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'}
            ),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Hacemos los campos obligatorios
        for field_name in self.fields:
            self.fields[field_name].required = True
