import os
import requests
from django.core.management.base import BaseCommand
from mascotasApp.models import Raza

class Command(BaseCommand):
    help = 'Sincroniza el catálogo oficial de razas desde The Dog API y The Cat API hacia la base de datos MySQL local.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Iniciando sincronización de razas desde APIs externas a la base de datos MySQL..."))

        dog_api_key = os.environ.get('DOG_API_KEY', 'live_4TGjH3hzSQSZWTwVS9PC594Mqwod9tNKnBXjacftd7jzkzKAjd6HzyKoKBVwoTTd')
        cat_api_key = os.environ.get('CAT_API_KEY', 'live_0pSJSxtCGfTiMBGuO0fbZKYvuuPIa5YTOg53fbidiZ9I4RgkwilzewdKDaryLx6H')

        creados_perros = 0
        existentes_perros = 0
        creados_gatos = 0
        existentes_gatos = 0

        # 1. Sincronizar razas de Perros desde The Dog API
        url_dog = "https://api.thedogapi.com/v1/breeds"
        headers_dog = {'x-api-key': dog_api_key} if dog_api_key else {}
        try:
            res_dog = requests.get(url_dog, headers=headers_dog, timeout=10)
            if res_dog.status_code == 200:
                razas_dog = res_dog.json()
                for item in razas_dog:
                    nombre = item.get('name', '').strip()
                    if not nombre:
                        continue
                    # Truncamos a 50 caracteres para asegurar compatibilidad con columna VARCHAR(50) de MySQL
                    nombre_limpio = nombre[:50].strip()
                    if Raza.objects.filter(nombre_raza__iexact=nombre_limpio).exists():
                        existentes_perros += 1
                    else:
                        Raza.objects.create(nombre_raza=nombre_limpio, especie='Perro')
                        creados_perros += 1
                self.stdout.write(self.style.SUCCESS(f"[The Dog API] Procesado: {creados_perros} nuevos perros agregados, {existentes_perros} ya existían."))
            else:
                self.stdout.write(self.style.ERROR(f"Error al conectar con The Dog API. Estado: {res_dog.status_code}"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Excepción al consultar The Dog API: {e}"))

        # 2. Sincronizar razas de Gatos desde The Cat API
        url_cat = "https://api.thecatapi.com/v1/breeds"
        headers_cat = {'x-api-key': cat_api_key} if cat_api_key else {}
        try:
            res_cat = requests.get(url_cat, headers=headers_cat, timeout=10)
            if res_cat.status_code == 200:
                razas_cat = res_cat.json()
                for item in razas_cat:
                    nombre = item.get('name', '').strip()
                    if not nombre:
                        continue
                    # Truncamos a 50 caracteres para columna VARCHAR(50) de MySQL
                    nombre_limpio = nombre[:50].strip()
                    if Raza.objects.filter(nombre_raza__iexact=nombre_limpio).exists():
                        existentes_gatos += 1
                    else:
                        Raza.objects.create(nombre_raza=nombre_limpio, especie='Gato')
                        creados_gatos += 1
                self.stdout.write(self.style.SUCCESS(f"[The Cat API] Procesado: {creados_gatos} nuevos gatos agregados, {existentes_gatos} ya existían."))
            else:
                self.stdout.write(self.style.ERROR(f"Error al conectar con The Cat API. Estado: {res_cat.status_code}"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Excepción al consultar The Cat API: {e}"))

        total_actual = Raza.objects.count()
        self.stdout.write(self.style.SUCCESS(
            f"\n¡Sincronización completada! Razas creadas: {creados_perros + creados_gatos} | Total en MySQL (Raza): {total_actual}"
        ))
