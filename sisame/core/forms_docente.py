# core/forms_docente.py

from django import forms
from django.contrib.auth import get_user_model
from .models import Alumno, Apoderado 

Usuario = get_user_model()


# ====================================================================
# === 1. Formulario base para los datos del Apoderado (Registro) ===
# ====================================================================

class ApoderadoFields(forms.Form):
    """Campos de datos requeridos para registrar un Apoderado."""
    
    # ⚠️ Los RUT deben ser únicos en el modelo, lo validaremos en clean
    apoderado_rut = forms.CharField(
        max_length=12,
        label="RUT del Apoderado (Obligatorio)",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 12345678-K'})
    )
    apoderado_nombre = forms.CharField(
        max_length=200,
        label="Nombre Completo del Apoderado",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre y Apellido'})
    )
    apoderado_telefono = forms.CharField(
        max_length=20,
        required=False, # Hacemos el teléfono opcional (como lo pediste, aunque lo haremos obligatorio por diseño si no pides lo contrario)
        label="Teléfono de Contacto",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: +569XXXXXXXX'})
    )
    apoderado_email = forms.EmailField(
        required=False, # Hacemos el email opcional (como lo pediste)
        label="Correo Electrónico (Opcional)",
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'ejemplo@correo.cl'})
    )


# ====================================================================
# === 2. Formulario para VINCULAR APODERADO (Docente) ===
# ====================================================================

class VincularApoderadoForm(ApoderadoFields):
    """
    Formulario usado por el Docente para registrar un Apoderado
    y asignarlo a un Alumno.
    """
    
    # Campo para desvincular un apoderado existente
    desvincular_apoderado = forms.BooleanField(
        required=False,
        label="Desvincular Apoderado Actual",
        help_text="Marque esta casilla si desea eliminar la vinculación existente."
    )

    def __init__(self, *args, **kwargs):
        # Necesitamos la instancia del alumno para la validación y guardado
        self.alumno_instance = kwargs.pop('instance', None)
        super().__init__(*args, **kwargs)
        
        # Si el alumno ya tiene un apoderado, pre-llenamos los campos
        if self.alumno_instance and self.alumno_instance.apoderado:
            apo = self.alumno_instance.apoderado
            self.fields['apoderado_rut'].initial = apo.RUT
            self.fields['apoderado_nombre'].initial = apo.nombre_completo
            self.fields['apoderado_telefono'].initial = apo.telefono
            self.fields['apoderado_email'].initial = apo.email

    def clean_apoderado_rut(self):
        """Valida que el RUT sea único si se va a crear un registro nuevo."""
        rut = self.cleaned_data.get('apoderado_rut')
        
        # Solo chequeamos si el RUT existe en *otro* registro
        if Apoderado.objects.exclude(id=self.alumno_instance.apoderado_id).filter(RUT=rut).exists():
             raise forms.ValidationError("Ya existe otro apoderado registrado con este RUT.")

        return rut

    def save(self, user):
        """Crea o actualiza el Apoderado y lo vincula al Alumno."""
        
        if self.cleaned_data.get('desvincular_apoderado'):
            # Si se elige desvincular, eliminamos la relación y salimos
            if self.alumno_instance.apoderado:
                self.alumno_instance.apoderado.delete() # Borrado físico del registro Apoderado
            self.alumno_instance.apoderado = None
            self.alumno_instance.save()
            return self.alumno_instance # Devolvemos el alumno actualizado

        # Datos para el nuevo registro de Apoderado
        data_apoderado = {
            'RUT': self.cleaned_data['apoderado_rut'],
            'nombre_completo': self.cleaned_data['apoderado_nombre'],
            'telefono': self.cleaned_data['apoderado_telefono'],
            'email': self.cleaned_data['apoderado_email'],
            'creado_por': user # Guardamos quién lo registró (el docente)
        }

        # 1. Crear o Actualizar el registro Apoderado
        if self.alumno_instance.apoderado:
            # Si ya tiene uno, lo actualizamos (el mismo registro)
            apoderado, created = Apoderado.objects.update_or_create(
                id=self.alumno_instance.apoderado_id, # Usamos el ID del registro actual
                defaults=data_apoderado
            )
        else:
            # Si no tiene, creamos uno nuevo
            apoderado = Apoderado.objects.create(**data_apoderado)

        # 2. VINCULAR el nuevo registro al Alumno
        self.alumno_instance.apoderado = apoderado
        self.alumno_instance.save()
        
        return self.alumno_instance