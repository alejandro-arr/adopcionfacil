from django.contrib import admin
from .models import Raza, Mascota, FormularioAdopcion, SeguimientoAdopcion, CategoriaCuidado, ContenidoEducativo, AlimentoSugerido

# Configuración avanzada para Mascota
class MascotaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'fk_raza', 'categoria', 'estado_adopcion')
    search_fields = ('nombre', 'categoria')
    list_filter = ('estado_adopcion', 'categoria')

# Configuración avanzada para FormularioAdopcion
class FormularioAdopcionAdmin(admin.ModelAdmin):
    list_display = ('id_formulario', 'fk_usuario', 'fk_mascota', 'estado', 'fecha_solicitud')
    search_fields = ('rut', 'fk_usuario__username', 'fk_mascota__nombre')
    list_filter = ('estado', 'fecha_solicitud')

# Registro de modelos
admin.site.register(Mascota, MascotaAdmin)
admin.site.register(FormularioAdopcion, FormularioAdopcionAdmin)
admin.site.register(Raza)
admin.site.register(SeguimientoAdopcion)
admin.site.register(CategoriaCuidado)
admin.site.register(ContenidoEducativo)
admin.site.register(AlimentoSugerido)