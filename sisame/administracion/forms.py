from django import forms
from .models import Usuario

class UsuarioForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, required=False)

    class Meta:
        model = Usuario
        fields = ['email', 'nombre', 'rol', 'is_active', 'is_staff']

    def save(self, commit=True):
        usuario = super().save(commit=False)
        if self.cleaned_data["password"]:
            usuario.set_password(self.cleaned_data["password"])
        if commit:
            usuario.save()
        return usuario
