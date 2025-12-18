from django import forms
from django.contrib.auth import get_user_model

Usuario = get_user_model()


class UsuarioForm(forms.ModelForm):
    # campos extras solo para el formulario
    password1 = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        required=False,
        help_text="Ingrese una contraseña."
    )
    password2 = forms.CharField(
        label="Confirmar contraseña",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        required=False,
        help_text="Repita la contraseña."
    )

    class Meta:
        model = Usuario
        fields = [
            "first_name",
            "last_name",
            "email",
            "rol",
            "is_active",
        ]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "rol": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        # tú ya lo tenías, lo dejo
        self.request_user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

        # ----------------------------------------------------------------------
        #  FILTRADO: Eliminamos el rol 'APO' para que no aparezca en el menú
        # ----------------------------------------------------------------------
        rol_choices = self.fields["rol"].choices
        # Creamos una nueva lista de opciones excluyendo el código 'APO'
        self.fields["rol"].choices = [
            (code, name) for code, name in rol_choices if code != "APO"
        ]
        # ----------------------------------------------------------------------

        # si es edición (ya existe), NO obligamos a poner clave
        if self.instance and self.instance.pk:
            self.fields["password1"].required = False
            self.fields["password2"].required = False
            self.fields["password1"].help_text = "Déjalo en blanco si no quieres cambiar la contraseña."
            self.fields["password2"].help_text = ""
        else:
            # si es creación, SÍ obligamos
            self.fields["password1"].required = True
            self.fields["password2"].required = True

    def clean(self):
        cleaned = super().clean()
        pwd1 = cleaned.get("password1")
        pwd2 = cleaned.get("password2")

        # si escribió una, validamos las dos
        if pwd1 or pwd2:
            if pwd1 != pwd2:
                raise forms.ValidationError("Las contraseñas no coinciden.")
            if len(pwd1) < 6:
                raise forms.ValidationError("La contraseña debe tener al menos 6 caracteres.")

        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        pwd1 = self.cleaned_data.get("password1")

        # si el admin escribió una clave, la seteamos ENCRIPTADA
        if pwd1:
            user.set_password(pwd1)

        if commit:
            user.save()
        return user
