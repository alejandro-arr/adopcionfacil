import os
import requests
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.contrib.auth.models import User, Group
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from .models import Mascota, Raza, CategoriaCuidado, ContenidoEducativo, FormularioAdopcion, AlimentoSugerido

# Helper para roles
def is_admin(user):
    return user.is_superuser or user.groups.filter(name='Admin').exists()

def index(request):
    mascotas = Mascota.objects.filter(estado_adopcion='DISPONIBLE').order_by('-id_mascota')[:3] 
    return render(request, 'index.html', {'mascotas': mascotas})

def registro(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        email = request.POST.get('email')
        passw = request.POST.get('password')
        confirm_passw = request.POST.get('confirm_password')
        
        if passw != confirm_passw:
            return render(request, 'registro.html', {'error': 'Las contraseñas no coinciden.'})
        
        if User.objects.filter(username=email).exists():
            return render(request, 'registro.html', {'error': 'El correo ya está registrado.'})
        
        # Crear usuario utilizando el correo como username
        user = User.objects.create_user(username=email, email=email, password=passw)
        user.first_name = nombre
        user.save()
        
        # Asignar a grupo por defecto
        grupo_adoptante, created = Group.objects.get_or_create(name='Adoptante')
        user.groups.add(grupo_adoptante)

        messages.success(request, '¡Usuario registrado exitosamente! Ahora puedes iniciar sesión.')
        return redirect('login')
    return render(request, 'registro.html')

def login_view(request):
    if request.method == 'POST':
        login_input = request.POST.get('email') # Puede ser email o username
        passw = request.POST.get('password')
        
        # Buscar usuario por email primero (por si fue creado por terminal)
        user_obj = User.objects.filter(email=login_input).first()
        username_to_auth = user_obj.username if user_obj else login_input
        
        user = authenticate(request, username=username_to_auth, password=passw)
        if user is not None:
            auth_login(request, user)
            messages.success(request, f'¡Bienvenido de vuelta, {user.first_name or user.username}!')
            if is_admin(user):
                return redirect('panel_admin')
            return redirect('index')
        else:
            return render(request, 'login.html', {'error': 'Credenciales incorrectas.'})
    return render(request, 'login.html')

def logout_view(request):
    auth_logout(request)
    messages.success(request, 'Has cerrado sesión correctamente.')
    return redirect('index')

# --- HELPER PARA THE DOG API Y THE CAT API (OPCIÓN 1 - GUÍA 04) ---
def obtener_datos_api_raza(query, especie=None):
    """
    Consulta servicios web externos (The Dog API y The Cat API) para obtener
    información estandarizada y verificada sobre una raza de mascota.

    Args:
        query (str): Nombre o término de búsqueda de la raza (ej. "Pug", "Siamese").
        especie (str, optional): Especie biológica del animal ("perro", "gato") para
            enrutar la prioridad de la consulta. Defaults to None.

    Returns:
        dict | None: Diccionario con los atributos normalizados de la raza
            (nombre, temperamento, esperanza de vida, peso, altura, convivencia, foto),
            o None si no se encuentran coincidencias.
    """
    if not query:
        return None
    
    # Obtención de credenciales de autenticación desde el entorno del sistema (con respaldo local)
    dog_api_key = os.environ.get('DOG_API_KEY', 'live_4TGjH3hzSQSZWTwVS9PC594Mqwod9tNKnBXjacftd7jzkzKAjd6HzyKoKBVwoTTd')
    cat_api_key = os.environ.get('CAT_API_KEY', 'live_0pSJSxtCGfTiMBGuO0fbZKYvuuPIa5YTOg53fbidiZ9I4RgkwilzewdKDaryLx6H')
    
    # Configuración de encabezados HTTP según el estándar de autenticación de las APIs (x-api-key)
    headers_dog = {'x-api-key': dog_api_key} if dog_api_key else {}
    headers_cat = {'x-api-key': cat_api_key} if cat_api_key else {}
    
    query_str = query.strip()
    especie_lower = str(especie).lower() if especie else ''
    
    # Lógica de enrutamiento optimizada: determina qué servicio consultar según la especie indicada
    buscar_en_dog = True
    buscar_en_cat = True
    
    if 'perro' in especie_lower or 'can' in especie_lower or 'dog' in especie_lower:
        buscar_en_cat = False  # Si es un perro, se omite la búsqueda en The Cat API para reducir latencia
    elif 'gato' in especie_lower or 'fel' in especie_lower or 'cat' in especie_lower:
        buscar_en_dog = False  # Si es un gato, se omite la búsqueda en The Dog API

    datos_api = None

    def consultar(api_type):
        """
        Subfunción encapsulada para ejecutar la petición HTTP GET al endpoint de búsqueda
        y normalizar la respuesta de la API seleccionada ('dog' o 'cat').
        """
        url_search = f"https://api.the{api_type}api.com/v1/breeds/search?q={query_str}"
        headers = headers_dog if api_type == 'dog' else headers_cat
        try:
            # Petición HTTP con tiempo de espera (timeout) de 5 segundos para prevenir bloqueos de red
            res = requests.get(url_search, headers=headers, timeout=5)
            if res.status_code == 200:
                razas = res.json()
                if razas and len(razas) > 0:
                    r = razas[0]  # Se selecciona el primer resultado como coincidencia principal
                    
                    # 1. Resolución de la fotografía oficial del animal
                    foto_url = None
                    if isinstance(r.get('image'), dict) and r['image'].get('url'):
                        foto_url = r['image']['url']
                    elif r.get('reference_image_id'):
                        # Si solo se provee un ID de referencia, se consulta el endpoint de imágenes específico
                        ref_id = r['reference_image_id']
                        url_img = f"https://api.the{api_type}api.com/v1/images/{ref_id}"
                        res_img = requests.get(url_img, headers=headers, timeout=5)
                        if res_img.status_code == 200 and res_img.json().get('url'):
                            foto_url = res_img.json().get('url')
                    
                    if not foto_url and r.get('id'):
                        # Búsqueda de respaldo en el catálogo general de imágenes por ID de raza
                        url_img_search = f"https://api.the{api_type}api.com/v1/images/search?breed_ids={r['id']}"
                        res_img_s = requests.get(url_img_search, headers=headers, timeout=5)
                        if res_img_s.status_code == 200 and len(res_img_s.json()) > 0:
                            foto_url = res_img_s.json()[0].get('url')

                    # 2. Extracción y formateo de parámetros físicos en sistema métrico
                    peso_str = r.get('weight', {}).get('metric', 'No especificado') if isinstance(r.get('weight'), dict) else 'No especificado'
                    altura_str = r.get('height', {}).get('metric', None) if isinstance(r.get('height'), dict) else None

                    # 3. Lógica inteligente de compatibilidad para la adopción y cuidados
                    compatibilidad_espacio = "Adaptable según el espacio y rutinas de paseo diario."
                    try:
                        import re
                        numeros = [int(n) for n in re.findall(r'\d+', str(peso_str))]
                        if numeros:
                            promedio_peso = sum(numeros) / len(numeros)
                            if promedio_peso < 10 or api_type == 'cat':
                                compatibilidad_espacio = "Ideal para vivir en departamento o espacios interiores reducidos."
                            elif promedio_peso <= 25:
                                compatibilidad_espacio = "Se adapta a casas o departamentos amplios con paseos frecuentes."
                            else:
                                compatibilidad_espacio = "Se aconseja casa con patio o jardín perimetral seguro para su bienestar."
                    except Exception:
                        pass

                    nivel_energia = r.get('energy_level', None)
                    temp_str = str(r.get('temperament', '')).lower()
                    if nivel_energia:
                        if int(nivel_energia) >= 4:
                            compatibilidad_rutina = "Alta demanda de tiempo (45-60 min diarios de actividad física y estimulación)."
                        elif int(nivel_energia) == 3:
                            compatibilidad_rutina = "Demanda moderada (30-45 min diarios de paseos y juego activo)."
                        else:
                            compatibilidad_rutina = "Baja demanda (20-30 min diarios. Compañero tranquilo ideal para rutinas relajadas)."
                    elif any(k in temp_str for k in ['active', 'energetic', 'working', 'hunting', 'sporting', 'lively']):
                        compatibilidad_rutina = "Alta demanda de tiempo (requiere ejercicio diario constante para evitar estrés)."
                    elif any(k in temp_str for k in ['calm', 'lazy', 'quiet', 'gentle', 'relaxed']):
                        compatibilidad_rutina = "Demanda moderada a baja (compañero tranquilo, ideal para rutinas relajadas)."
                    else:
                        compatibilidad_rutina = "Demanda de tiempo regular (caminatas diarias y juego de intensidad media)."

                    amig_ninos = r.get('child_friendly', None)
                    if amig_ninos is not None:
                        if int(amig_ninos) >= 4:
                            compatibilidad_familia = "¡Excelente para familias! Alta tolerancia y sociabilidad con niños."
                        elif int(amig_ninos) <= 2:
                            compatibilidad_familia = "Prefiere hogares tranquilos sin niños pequeños o con niños mayores respetuosos."
                        else:
                            compatibilidad_familia = "Convivencia positiva con socialización y supervisión adecuada."
                    else:
                        compatibilidad_familia = "Se recomienda pautas de socialización temprana en el hogar."

                    # 4. Retorno del diccionario normalizado y enriquecido para su consumo en las plantillas Django
                    return {
                        'fuente_api': 'The Dog API' if api_type == 'dog' else 'The Cat API',
                        'nombre_api': r.get('name', query_str.capitalize()),
                        'origen': r.get('origin', None),
                        'temperamento': r.get('temperament', 'No especificado'),
                        'esperanza_vida': r.get('life_span', 'No especificada'),
                        'peso': peso_str,
                        'altura': altura_str,
                        'grupo_raza': r.get('breed_group', r.get('bred_for', None)),
                        'descripcion': r.get('description', None),
                        'amigabilidad_ninos': r.get('child_friendly', None),
                        'amigabilidad_perros': r.get('dog_friendly', None),
                        'nivel_energia': r.get('energy_level', None),
                        'compatibilidad_espacio': compatibilidad_espacio,
                        'compatibilidad_rutina': compatibilidad_rutina,
                        'compatibilidad_familia': compatibilidad_familia,
                        'foto_url': foto_url
                    }
        except Exception as e:
            # Captura silenciada de excepciones de red para evitar fallos críticos 500 en la vista principal
            pass
        return None

    # Ejecución secuencial y de respaldo según la especie detectada
    if buscar_en_dog:
        datos_api = consultar('dog')
    if not datos_api and buscar_en_cat:
        datos_api = consultar('cat')
    if not datos_api and not buscar_en_cat:
        datos_api = consultar('cat')
    elif not datos_api and not buscar_en_dog:
        datos_api = consultar('dog')

    return datos_api

def sincronizar_razas_con_api():
    """
    Sincroniza todas las razas oficiales desde The Dog API y The Cat API hacia la tabla
    MySQL local (Raza). Trunca a 50 caracteres para cumplir con VARCHAR(50) en MySQL.
    """
    dog_api_key = os.environ.get('DOG_API_KEY', 'live_4TGjH3hzSQSZWTwVS9PC594Mqwod9tNKnBXjacftd7jzkzKAjd6HzyKoKBVwoTTd')
    cat_api_key = os.environ.get('CAT_API_KEY', 'live_0pSJSxtCGfTiMBGuO0fbZKYvuuPIa5YTOg53fbidiZ9I4RgkwilzewdKDaryLx6H')

    creados_perros, creados_gatos = 0, 0

    # 1. Perros
    headers_dog = {'x-api-key': dog_api_key} if dog_api_key else {}
    try:
        res_dog = requests.get("https://api.thedogapi.com/v1/breeds", headers=headers_dog, timeout=10)
        if res_dog.status_code == 200:
            for item in res_dog.json():
                nombre = item.get('name', '').strip()
                if nombre:
                    nombre_limpio = nombre[:50].strip()
                    if not Raza.objects.filter(nombre_raza__iexact=nombre_limpio).exists():
                        Raza.objects.create(nombre_raza=nombre_limpio, especie='Perro')
                        creados_perros += 1
    except Exception:
        pass

    # 2. Gatos
    headers_cat = {'x-api-key': cat_api_key} if cat_api_key else {}
    try:
        res_cat = requests.get("https://api.thecatapi.com/v1/breeds", headers=headers_cat, timeout=10)
        if res_cat.status_code == 200:
            for item in res_cat.json():
                nombre = item.get('name', '').strip()
                if nombre:
                    nombre_limpio = nombre[:50].strip()
                    if not Raza.objects.filter(nombre_raza__iexact=nombre_limpio).exists():
                        Raza.objects.create(nombre_raza=nombre_limpio, especie='Gato')
                        creados_gatos += 1
    except Exception:
        pass

    return {
        'creados_perros': creados_perros,
        'creados_gatos': creados_gatos,
        'total_creados': creados_perros + creados_gatos,
        'total_bd': Raza.objects.count()
    }

# --- GUÍAS DE CUIDADO Y CATÁLOGO DE SALUD ---
def guia_cuidados(request):
    """
    Vista principal para el buscador de fichas de cuidado animal y validación de razas.
    Integra la base de datos local (Raza y ContenidoEducativo) con datos en tiempo real
    de APIs externas para ofrecer una ficha médica y conductual completa.
    """
    query = request.GET.get('buscar_raza')
    cuidados = None
    raza_encontrada = None
    datos_api = None

    if query:
        # 1. Búsqueda local en el modelo Raza utilizando coincidencia insensible a mayúsculas/minúsculas (icontains)
        raza_encontrada = Raza.objects.filter(nombre_raza__icontains=query).first()
        if raza_encontrada:
            # Si se encuentra en BD local, se extraen sus fichas educativas asociadas
            cuidados = ContenidoEducativo.objects.filter(fk_raza=raza_encontrada)
        
        # 2. Consulta de verificación y enriquecimiento en APIs externas (The Dog / The Cat API)
        especie_buscar = raza_encontrada.especie if raza_encontrada else None
        datos_api = obtener_datos_api_raza(query, especie=especie_buscar)

    data = {
        'cuidados': cuidados,
        'raza': raza_encontrada,
        'query': query,
        'datos_api': datos_api
    }
    return render(request, 'cuidados_animales_generico.html', data)

def catalogo_alimentos(request):
    try:
        alimentos_perros = list(AlimentoSugerido.objects.filter(especie='perro').order_by('-precio_estimado'))
        alimentos_gatos = list(AlimentoSugerido.objects.filter(especie='gato').order_by('-precio_estimado'))
        alimentos_exoticos = list(AlimentoSugerido.objects.filter(especie='exótica').order_by('-precio_estimado'))
    except Exception as e:
        alimentos_perros, alimentos_gatos, alimentos_exoticos = [], [], []

    context = {
        'alimentos_perros': alimentos_perros,
        'alimentos_gatos': alimentos_gatos,
        'alimentos_exoticos': alimentos_exoticos
    }
    return render(request, 'catalogo_alimentos.html', context)

# --- ADMIN / CRUD ---
@login_required
def crear_alimento(request):
    if not is_admin(request.user): return redirect('index')
    if request.method == 'POST':
        AlimentoSugerido.objects.create(
            calidad=request.POST.get('calidad'), marca=request.POST.get('marca'),
            precio_estimado=request.POST.get('precio_estimado'), descripcion=request.POST.get('descripcion'),
            especie=request.POST.get('especie')
        )
        messages.success(request, 'Alimento sugerido creado con éxito.')
        return redirect('catalogo_alimentos')
    return render(request, 'crear_alimento.html')

@login_required
def eliminar_alimento(request, id_alimento):
    if is_admin(request.user):
        get_object_or_404(AlimentoSugerido, id_alimento=id_alimento).delete()
        messages.warning(request, 'Alimento sugerido eliminado.')
    return redirect('catalogo_alimentos')

@login_required
def gestionar_usuarios(request):
    if not is_admin(request.user): return redirect('index')
    return render(request, 'gestionar_usuarios.html', {'usuarios': User.objects.all()})

@login_required
def eliminar_usuario(request, id_usuario):
    if is_admin(request.user):
        User.objects.filter(id=id_usuario).delete()
        messages.warning(request, 'Usuario eliminado del sistema.')
    return redirect('gestionar_usuarios')

@login_required
def cambiar_rol_usuario(request, id_usuario):
    if not is_admin(request.user): return redirect('index')
    usuario = get_object_or_404(User, id=id_usuario)
    usuario.is_superuser = not usuario.is_superuser
    usuario.save()
    messages.info(request, f'Rol del usuario {usuario.username} actualizado.')
    return redirect('gestionar_usuarios')

@login_required
def gestionar_mascotas(request):
    if not is_admin(request.user): return redirect('index')
    return render(request, 'gestionar_mascotas.html', {'mascotas': Mascota.objects.all()})

@login_required
def gestionar_solicitudes(request):
    if not is_admin(request.user): return redirect('index')
    return render(request, 'gestionar_solicitudes.html', {'solicitudes': FormularioAdopcion.objects.all()})

@login_required
def panel_admin(request):
    if not is_admin(request.user): return redirect('index')
    return render(request, 'panel_admin.html', {
        'total_usuarios': User.objects.count(),
        'total_mascotas': Mascota.objects.count(),
        'total_solicitudes': FormularioAdopcion.objects.count(),
        'total_alimentos': AlimentoSugerido.objects.count(),
        'total_razas': Raza.objects.count(),
    })

@login_required
def sincronizar_razas_admin(request):
    if not is_admin(request.user): return redirect('index')
    res = sincronizar_razas_con_api()
    messages.success(
        request,
        f"¡Catálogo de razas sincronizado con MySQL! Se añadieron {res['total_creados']} nuevas razas oficiales ({res['creados_perros']} perros, {res['creados_gatos']} gatos). Total en DB: {res['total_bd']} razas."
    )
    return redirect('panel_admin')

# --- ADOPCIONES ---
@login_required
def ir_a_formulario(request, id_mascota):
    return render(request, 'formulario_adopcion.html', {'mascota': get_object_or_404(Mascota, id_mascota=id_mascota)})

@login_required
def procesar_adopcion(request, id_mascota):
    if request.method == 'POST':
        mascota = get_object_or_404(Mascota, id_mascota=id_mascota)
        FormularioAdopcion.objects.create(
            fk_usuario=request.user,
            fk_mascota=mascota, rut=request.POST.get('rut'), telefono=request.POST.get('telefono'),
            ocupacion=request.POST.get('ocupacion'), vive_ninos=request.POST.get('vive_con_niños'),
            otras_mascotas=request.POST.get('otras_mascotas'), cierre_perimetral=request.POST.get('cierre_perimetral'),
            emergencia_medica=request.POST.get('emergencia_medica'), estado='PENDIENTE'
        )
        messages.success(request, '¡Tu solicitud de adopción fue enviada con éxito!')
        return render(request, 'exito_adopcion.html', {'nombre_mascota': mascota.nombre})
    return redirect('lista_adopciones')

def lista_adopciones(request):
    return render(request, 'adopciones.html', {'mascotas': Mascota.objects.filter(estado_adopcion='DISPONIBLE')})

@login_required
def dar_en_adopcion(request):
    if request.method == 'POST':
        Mascota.objects.create(
            nombre=request.POST.get('nombre'), fk_raza=Raza.objects.get(id_raza=request.POST.get('fk_raza')),
            fk_usuario=request.user,
            categoria=request.POST.get('categoria'), descripcion=request.POST.get('descripcion'),
            foto=request.FILES.get('foto'), estado_adopcion='DISPONIBLE'
        )
        messages.success(request, '¡Mascota publicada exitosamente para adopción!')
        return redirect('lista_adopciones')
    return render(request, 'dar_adopcion_mascota.html', {'razas': Raza.objects.all()})

@login_required
def editar_mascota(request, id_mascota):
    mascota = get_object_or_404(Mascota, id_mascota=id_mascota)
    if request.method == 'POST':
        mascota.nombre = request.POST.get('nombre')
        mascota.save()
        messages.success(request, 'Datos de la mascota actualizados exitosamente.')
        return redirect('gestionar_mascotas' if is_admin(request.user) else 'lista_adopciones')
    return render(request, 'editar_mascota.html', {'mascota': mascota, 'razas': Raza.objects.all()})

@login_required
def eliminar_mascota(request, id_mascota):
    get_object_or_404(Mascota, id_mascota=id_mascota).delete()
    messages.warning(request, 'Mascota eliminada del sistema.')
    return redirect('gestionar_mascotas' if is_admin(request.user) else 'lista_adopciones')

@login_required
def mis_solicitudes(request):
    return render(request, 'mis_solicitudes.html', {'solicitudes': FormularioAdopcion.objects.filter(fk_usuario=request.user)})

@login_required
def solicitudes_recibidas(request):
    solicitudes = FormularioAdopcion.objects.all() if is_admin(request.user) else FormularioAdopcion.objects.filter(fk_mascota__fk_usuario=request.user)
    return render(request, 'solicitudes_recibidas.html', {'solicitudes': solicitudes})

@login_required
def cambiar_estado_solicitud(request, id_formulario, nuevo_estado):
    solicitud = get_object_or_404(FormularioAdopcion, id_formulario=id_formulario)
    solicitud.estado = nuevo_estado
    solicitud.save()
    if nuevo_estado == 'APROBADO':
        mascota = solicitud.fk_mascota
        mascota.estado_adopcion = 'ADOPTADO'
        mascota.save()
    messages.info(request, f'Estado de la solicitud actualizado a {nuevo_estado}.')
    return redirect('gestionar_solicitudes' if is_admin(request.user) else 'solicitudes_recibidas')

@login_required
def ver_perfil(request):
    return render(request, 'perfil.html', {'usuario': request.user})

# --- TOQUES DISTINTIVOS: SESIONES Y COOKIES ---

def toggle_dark_mode(request):
    # Cambia la preferencia de modo oscuro guardada en una Cookie
    response = redirect(request.META.get('HTTP_REFERER', 'index'))
    tema_actual = request.COOKIES.get('tema_oscuro', 'falso')
    
    if tema_actual == 'verdadero':
        response.set_cookie('tema_oscuro', 'falso', max_age=86400)
    else:
        response.set_cookie('tema_oscuro', 'verdadero', max_age=86400)
    
    return response

@login_required
def agregar_favorito(request, id_mascota):
    favoritos = request.session.get('favoritos', [])
    if id_mascota not in favoritos:
        favoritos.append(id_mascota)
        request.session['favoritos'] = favoritos
        messages.success(request, '¡Mascota agregada a tus favoritos!')
    else:
        messages.info(request, 'Esta mascota ya está en tus favoritos.')
    return redirect('ver_favoritos')

@login_required
def eliminar_favorito(request, id_mascota):
    favoritos = request.session.get('favoritos', [])
    if id_mascota in favoritos:
        favoritos.remove(id_mascota)
        request.session['favoritos'] = favoritos
        messages.warning(request, 'Mascota eliminada de favoritos.')
    return redirect('ver_favoritos')

@login_required
def ver_favoritos(request):
    favoritos_ids = request.session.get('favoritos', [])
    mascotas_favoritas = Mascota.objects.filter(id_mascota__in=favoritos_ids)
    return render(request, 'favoritos.html', {'mascotas': mascotas_favoritas})