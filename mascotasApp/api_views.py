import os
import requests
from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticatedOrReadOnly
from django.contrib.auth.models import User
from .models import Mascota, Raza
from .serializers import MascotaSerializer, RazaSerializer

class MascotaViewSet(viewsets.ModelViewSet):
    """
    ViewSet RESTful para gestionar las operaciones CRUD de Mascotas.
    Permite consultar (GET), crear (POST), editar (PUT/PATCH) y eliminar (DELETE) registros.
    """
    queryset = Mascota.objects.all().order_by('-id_mascota')
    serializer_class = MascotaSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]  # Seguridad: GET público, POST/PUT/DELETE requiere autenticación (401)

    def perform_create(self, serializer):
        # Asignar automáticamente el usuario actual o un usuario por defecto para pruebas
        usuario = self.request.user if self.request.user.is_authenticated else User.objects.first()
        serializer.save(fk_usuario=usuario)


class RazaViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet de solo lectura para listar las razas disponibles en formato JSON.
    """
    queryset = Raza.objects.all()
    serializer_class = RazaSerializer
    permission_classes = [AllowAny]


class CatalogoRazasExternasView(APIView):
    """
    Vista REST que consume The Dog API / The Cat API para proveer
    el catálogo dinámico de razas al frontend en formato JSON.
    """
    permission_classes = [AllowAny]

    def get(self, request, especie, *args, **kwargs):
        especie_lower = especie.lower()
        if 'perro' in especie_lower or 'dog' in especie_lower or 'can' in especie_lower:
            url = "https://api.thedogapi.com/v1/breeds"
            api_key = os.environ.get('DOG_API_KEY', 'live_4TGjH3hzSQSZWTwVS9PC594Mqwod9tNKnBXjacftd7jzkzKAjd6HzyKoKBVwoTTd')
        elif 'gato' in especie_lower or 'cat' in especie_lower or 'fel' in especie_lower:
            url = "https://api.thecatapi.com/v1/breeds"
            api_key = os.environ.get('CAT_API_KEY', 'live_0pSJSxtCGfTiMBGuO0fbZKYvuuPIa5YTOg53fbidiZ9I4RgkwilzewdKDaryLx6H')
        else:
            return Response(
                {"error": "Especie no soportada. Use 'perro' o 'gato'."},
                status=status.HTTP_400_BAD_REQUEST
            )

        headers = {
            'x-api-key': api_key,
            'Accept': 'application/json'
        }

        try:
            respuesta = requests.get(url, headers=headers, timeout=5)
            if respuesta.status_code == 200:
                datos_json = respuesta.json()
                razas_procesadas = []
                for item in datos_json[:15]:  # Limitar para optimizar visualización en pruebas
                    razas_procesadas.append({
                        "id_externo": item.get("id"),
                        "nombre_raza": item.get("name"),
                        "temperamento": item.get("temperament", "Información no disponible"),
                        "origen": item.get("origin", "Desconocido"),
                        "esperanza_vida": item.get("life_span"),
                        "imagen_referencia": item.get("image", {}).get("url") if isinstance(item.get("image"), dict) else None
                    })
                
                return Response({
                    "success": True,
                    "fuente": "The Dog API" if 'perro' in especie_lower else "The Cat API",
                    "total_extraido": len(razas_procesadas),
                    "razas": razas_procesadas
                }, status=status.HTTP_200_OK)
            else:
                return Response(
                    {"error": f"Error del servicio externo: {respuesta.status_code}"},
                    status=status.HTTP_502_BAD_GATEWAY
                )

        except requests.exceptions.RequestException as e:
            return Response(
                {"error": "Fallo de conexión con el servicio externo de mascotas.", "detalle": str(e)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
