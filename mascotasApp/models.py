from django.db import models
from django.utils import timezone

from django.contrib.auth.models import User

# Nota: Los modelos Rol y Usuario manuales fueron eliminados para 
# utilizar el sistema de autenticación nativo de Django (User).

# ======================
#         RAZA
# ======================
class Raza(models.Model):
    """
    Modelo relacional que representa el catálogo de razas y especies biológicas (Perro/Gato).
    """
    id_raza = models.AutoField(primary_key=True, db_column='ID_RAZA')
    especie = models.CharField(max_length=30, db_column='ESPECIE')
    nombre_raza = models.CharField(max_length=50, db_column='NOMBRE_RAZA')

    class Meta:
        managed = True
        db_table = 'raza'

    def __str__(self):
        return f"{self.nombre_raza} ({self.especie})"

# ======================
#       MASCOTA
# ======================
class Mascota(models.Model):
    """
    Modelo principal para la gestión de fichas de mascotas publicadas en adopción.
    Vincula relaciones foráneas con el usuario publicador y la raza de la mascota.
    """
    id_mascota = models.AutoField(primary_key=True, db_column='ID_MASCOTA')
    fk_raza = models.ForeignKey(Raza, on_delete=models.CASCADE, db_column='FK_RAZA')
    fk_usuario = models.ForeignKey(User, on_delete=models.CASCADE, db_column='FK_USUARIO')
    nombre = models.CharField(max_length=50, db_column='NOMBRE')
    fecha_nacimiento = models.DateField(db_column='FECHA_NACIMIENTO', null=True, blank=True)
    categoria = models.CharField(max_length=30, db_column='CATEGORIA')
    descripcion = models.TextField(db_column='DESCRIPCION', null=True, blank=True)
    estado_salud = models.CharField(max_length=100, db_column='ESTADO_SALUD', null=True, blank=True)
    comportamiento = models.CharField(max_length=100, db_column='COMPORTAMIENTO', null=True, blank=True)
    estado_adopcion = models.CharField(max_length=30, db_column='ESTADO_ADOPCION', default='DISPONIBLE')
    foto = models.ImageField(upload_to='mascotas/', null=True, blank=True, db_column='FOTO')

    class Meta:
        managed = True
        db_table = 'mascota'

    def __str__(self):
        return self.nombre

# ======================
#  FORMULARIO ADOPCIÓN
# ======================
class FormularioAdopcion(models.Model):
    """
    Modelo transaccional que registra las solicitudes de adopción emitidas por los adoptantes.
    Controla el estado de aprobación ('PENDIENTE', 'APROBADO', 'RECHAZADO').
    """
    id_formulario = models.AutoField(primary_key=True, db_column='ID_FORMULARIO')
    fk_usuario = models.ForeignKey(User, on_delete=models.CASCADE, db_column='FK_USUARIO')
    fk_mascota = models.ForeignKey(Mascota, on_delete=models.CASCADE, db_column='FK_MASCOTA')
    rut = models.CharField(max_length=12, db_column='RUT')
    telefono = models.CharField(max_length=20, db_column='TELEFONO')
    ocupacion = models.CharField(max_length=100, db_column='OCUPACION')
    vive_ninos = models.CharField(max_length=50, db_column='VIVE_NINOS')
    otras_mascotas = models.CharField(max_length=50, db_column='OTRAS_MASCOTAS')
    cierre_perimetral = models.TextField(db_column='CIERRE_PERIMETRAL')
    emergencia_medica = models.TextField(db_column='EMERGENCIA_MEDICA')
    fecha_solicitud = models.DateTimeField(auto_now_add=True, db_column='FECHA_SOLICITUD')
    estado = models.CharField(max_length=30, default='PENDIENTE', db_column='ESTADO')

    class Meta:
        managed = True
        db_table = 'formulario_adopcion'

    def __str__(self):
        return f"Solicitud {self.id_formulario} - {self.fk_usuario.username}"

# ======================
#  SEGUIMIENTO ADOPCIÓN
# ======================
class SeguimientoAdopcion(models.Model):
    id_seguimiento = models.AutoField(primary_key=True, db_column='ID_SEGUIMIENTO')
    fk_formulario = models.ForeignKey(FormularioAdopcion, on_delete=models.CASCADE, db_column='FK_FORMULARIO')
    fecha_contacto = models.DateField(db_column='FECHA_CONTACTO', default=timezone.now)
    observaciones = models.TextField(db_column='OBSERVACIONES', null=True, blank=True)
    estado_bienestar = models.CharField(max_length=100, db_column='ESTADO_BIENESTAR', null=True, blank=True)

    class Meta:
        managed = True
        db_table = 'seguimiento_adopcion'

    def __str__(self):
        return f"Seguimiento {self.id_seguimiento}"

# ======================
#  CATEGORIA CUIDADO
# ======================
class CategoriaCuidado(models.Model):
    id_categoria = models.AutoField(primary_key=True, db_column='ID_CATEGORIA')
    nombre = models.CharField(max_length=50, db_column='NOMBRE')
    descripcion = models.TextField(db_column='DESCRIPCION', null=True, blank=True)

    class Meta:
        managed = True
        db_table = 'categoria_cuidado'

    def __str__(self):
        return self.nombre

# ======================
#  CONTENIDO EDUCATIVO
# ======================
class ContenidoEducativo(models.Model):
    id_contenido = models.AutoField(primary_key=True, db_column='ID_CONTENIDO')
    fk_categoria = models.ForeignKey(CategoriaCuidado, on_delete=models.CASCADE, db_column='FK_CATEGORIA')
    fk_raza = models.ForeignKey(Raza, on_delete=models.SET_NULL, null=True, blank=True, db_column='FK_RAZA')
    titulo = models.CharField(max_length=100, db_column='TITULO')
    fecha_publicacion = models.DateField(db_column='FECHA_PUBLICACION', default=timezone.now)

    class Meta:
        managed = True
        db_table = 'contenido_educativo'

    def __str__(self):
        return self.titulo

# ======================
#  ALIMENTO SUGERIDO
# ======================
class AlimentoSugerido(models.Model):
    id_alimento = models.AutoField(primary_key=True, db_column='ID_ALIMENTO')
    especie = models.CharField(max_length=50, db_column='ESPECIE')
    calidad = models.CharField(max_length=50, db_column='CALIDAD')
    marca = models.CharField(max_length=50, db_column='MARCA')
    precio_estimado = models.IntegerField(db_column='PRECIO_ESTIMADO')
    descripcion = models.CharField(max_length=255, db_column='DESCRIPCION')

    class Meta:
        managed = True
        db_table = 'alimento_sugerido'