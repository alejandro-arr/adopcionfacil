from django.contrib import admin
from django.urls import path, include
from django.conf import settings 
from django.conf.urls.static import static 
from rest_framework import routers
from mascotasApp import views, api_views

# --- ENRUTADOR API RESTFUL ---
router = routers.DefaultRouter()
router.register(r'mascotas', api_views.MascotaViewSet, basename='api_mascotas')
router.register(r'razas', api_views.RazaViewSet, basename='api_razas')

urlpatterns = [
    # --- ADMIN NATIVO ---
    path('admin/', admin.site.urls),

    # --- PÁGINA PRINCIPAL ---
    path('', views.index, name='index'),

    # --- USUARIOS ---
    path('registro/', views.registro, name='registro'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('mi-perfil/', views.ver_perfil, name='ver_perfil'),

    # --- TOQUES DISTINTIVOS (NUEVOS) ---
    path('toggle-dark-mode/', views.toggle_dark_mode, name='toggle_dark_mode'),
    path('favoritos/', views.ver_favoritos, name='ver_favoritos'),
    path('favoritos/agregar/<int:id_mascota>/', views.agregar_favorito, name='agregar_favorito'),
    path('favoritos/eliminar/<int:id_mascota>/', views.eliminar_favorito, name='eliminar_favorito'),

    # --- VISTAS PARA EL ADOPTANTE (Rol 1) ---
    path('mis-solicitudes/', views.mis_solicitudes, name='mis_solicitudes'),

    # --- VISTAS PARA EL DUEÑO (Rol 2) ---
    path('solicitudes-recibidas/', views.solicitudes_recibidas, name='solicitudes_recibidas'),
    path('cambiar-estado/<int:id_formulario>/<str:nuevo_estado>/', views.cambiar_estado_solicitud, name='cambiar_estado'),

    # --- GUÍA DE CUIDADOS Y RECURSOS ---
    path('cuidados/', views.guia_cuidados, name='guia_cuidados'),
    path('catalogo-alimentos/', views.catalogo_alimentos, name='catalogo_alimentos'),

    # --- CRUD MASCOTAS ---
    path('adopciones/', views.lista_adopciones, name='lista_adopciones'),
    path('dar-en-adopcion/', views.dar_en_adopcion, name='dar_en_adopcion'),
    path('editar-mascota/<int:id_mascota>/', views.editar_mascota, name='editar_mascota'),
    path('eliminar-mascota/<int:id_mascota>/', views.eliminar_mascota, name='eliminar_mascota'),

    # --- FLUJO DE ADOPCIÓN ---
    path('adoptar/<int:id_mascota>/', views.ir_a_formulario, name='ir_a_formulario'),
    path('procesar_adopcion/<int:id_mascota>/', views.procesar_adopcion, name='procesar_adopcion'),

    # ==========================================================
    #   NUEVAS RUTAS EXCLUSIVAS DEL CONTROL DE ADMIN (ROL 3)
    # ==========================================================
    path('panel-admin/', views.panel_admin, name='panel_admin'),
    path('panel-admin/usuarios/', views.gestionar_usuarios, name='gestionar_usuarios'),
    path('panel-admin/mascotas/', views.gestionar_mascotas, name='gestionar_mascotas'),
    path('panel-admin/solicitudes/', views.gestionar_solicitudes, name='gestionar_solicitudes'),
    path('panel-admin/sincronizar-razas/', views.sincronizar_razas_admin, name='sincronizar_razas_admin'),
    
    # --- RUTAS DE GESTIÓN CRUD DE USUARIOS EN XAMPP ---
    path('panel-admin/usuarios/eliminar/<int:id_usuario>/', views.eliminar_usuario, name='eliminar_usuario'),
    path('panel-admin/usuarios/cambiar-rol/<int:id_usuario>/', views.cambiar_rol_usuario, name='cambiar_rol_usuario'),
    
    # --- ACCIONES CRUD DEL ADMIN PARA RECURSOS (XAMPP) ---
    path('alimentos/crear/', views.crear_alimento, name='crear_alimento'),
    path('alimentos/eliminar/<int:id_alimento>/', views.eliminar_alimento, name='eliminar_alimento'),

    # ==========================================================
    #   ENDPOINTS API RESTFUL (DJANGO REST FRAMEWORK 
    # ==========================================================
    path('api/v1/', include(router.urls)),
    path('api/v1/catalogo-externo/<str:especie>/', api_views.CatalogoRazasExternasView.as_view(), name='api_catalogo_externo'),
]

# CONFIGURACIÓN PARA ARCHIVOS MEDIA Y STATIC
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    # urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)