from rest_framework import serializers
from .models import Mascota, Raza

class RazaSerializer(serializers.ModelSerializer):
    """Serializer auxiliar para anidar datos de la raza."""
    class Meta:
        model = Raza
        fields = ['id_raza', 'especie', 'nombre_raza']

class MascotaSerializer(serializers.ModelSerializer):
    """
    Serializer principal para exponer la información de mascotas en la API.
    Incluye relaciones anidadas y validaciones personalizadas.
    """
    raza_detalle = RazaSerializer(source='fk_raza', read_only=True)

    class Meta:
        model = Mascota
        fields = [
            'id_mascota', 
            'nombre', 
            'fk_raza', 
            'raza_detalle',
            'fk_usuario',
            'categoria',
            'descripcion',
            'estado_salud', 
            'comportamiento',
            'estado_adopcion', 
            'fecha_nacimiento',
            'foto'
        ]
        read_only_fields = ['id_mascota', 'fk_usuario']

    def validate_nombre(self, value):
        if len(value.strip()) < 2:
            raise serializers.ValidationError("El nombre de la mascota debe tener al menos 2 caracteres.")
        return value.capitalize()
