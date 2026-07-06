from django import forms
from .models import Mascota

class MascotaForm(forms.ModelForm):
    class Meta:
        model = Mascota
        fields = '__all__' # Esto incluye todos los campos (nombre, raza, salud, etc.)
        widgets = {
            'fecha_nacimiento': forms.DateInput(attrs={'type': 'date'}),
        }