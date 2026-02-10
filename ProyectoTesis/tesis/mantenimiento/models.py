from django.db import models
from django.contrib.auth.models import User  # ¡AGREGAR ESTA IMPORTACIÓN!
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone

class Equipo(models.Model):
    TIPO_EQUIPO_CHOICES = [
        ('motor', 'Motor Eléctrico'),
        ('compresor', 'Compresor'),
        ('bomba', 'Bomba'),
        ('ventilador', 'Ventilador'),
        ('transformador', 'Transformador'),
        ('generador', 'Generador'),
    ]
    
    ESTADO_EQUIPO_CHOICES = [
        ('operativo', 'Operativo'),
        ('mantenimiento', 'En Mantenimiento'),
        ('falla', 'Con Falla'),
        ('retirado', 'Retirado'),
    ]
    
    codigo = models.CharField(max_length=20, primary_key=True, verbose_name="Código del Equipo")
    nombre = models.CharField(max_length=100, verbose_name="Nombre del Equipo")
    tipo = models.CharField(max_length=20, choices=TIPO_EQUIPO_CHOICES, verbose_name="Tipo de Equipo")
    marca = models.CharField(max_length=50, verbose_name="Marca")
    modelo = models.CharField(max_length=50, verbose_name="Modelo")
    serial = models.CharField(max_length=50, unique=True, verbose_name="Número de Serie")
    ubicacion = models.CharField(max_length=100, verbose_name="Ubicación")
    fecha_instalacion = models.DateField(verbose_name="Fecha de Instalación")
    ultimo_mantenimiento = models.DateField(null=True, blank=True, verbose_name="Último Mantenimiento")
    proximo_mantenimiento = models.DateField(null=True, blank=True, verbose_name="Próximo Mantenimiento")
    estado = models.CharField(max_length=20, choices=ESTADO_EQUIPO_CHOICES, default='operativo', verbose_name="Estado")
    potencia_kw = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Potencia (KW)")
    voltaje = models.DecimalField(max_digits=6, decimal_places=1, verbose_name="Voltaje (V)")
    corriente_nominal = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="Corriente Nominal (A)")
    horas_operacion = models.IntegerField(default=0, verbose_name="Horas de Operación")
    costo_adquisicion = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Costo de Adquisición")
    observaciones = models.TextField(blank=True, null=True, verbose_name="Observaciones")
    
    class Meta:
        verbose_name = "Equipo"
        verbose_name_plural = "Equipos"
        ordering = ['codigo']
    
    def __str__(self):
        return f"{self.codigo} - {self.nombre}"

class Sensor(models.Model):
    TIPO_SENSOR_CHOICES = [
        ('temperatura', 'Temperatura'),
        ('vibracion', 'Vibración'),
        ('corriente', 'Corriente'),
        ('voltaje', 'Voltaje'),
        ('presion', 'Presión'),
        ('nivel', 'Nivel'),
        ('flujo', 'Flujo'),
    ]
    
    UNIDAD_CHOICES = [
        ('°C', 'Grados Celsius'),
        ('mm/s', 'Milímetros por segundo'),
        ('A', 'Amperios'),
        ('V', 'Voltios'),
        ('bar', 'Bar'),
        ('%', 'Porcentaje'),
        ('m3/h', 'Metros cúbicos por hora'),
    ]
    
    codigo = models.CharField(max_length=20, primary_key=True, verbose_name="Código del Sensor")
    equipo = models.ForeignKey(Equipo, on_delete=models.CASCADE, related_name='sensores', verbose_name="Equipo")
    tipo = models.CharField(max_length=20, choices=TIPO_SENSOR_CHOICES, verbose_name="Tipo de Sensor")
    ubicacion = models.CharField(max_length=100, verbose_name="Ubicación en el Equipo")
    unidad = models.CharField(max_length=10, choices=UNIDAD_CHOICES, verbose_name="Unidad de Medida")
    rango_min = models.DecimalField(max_digits=8, decimal_places=2, verbose_name="Rango Mínimo")
    rango_max = models.DecimalField(max_digits=8, decimal_places=2, verbose_name="Rango Máximo")
    valor_normal = models.DecimalField(max_digits=8, decimal_places=2, verbose_name="Valor Normal")
    fecha_instalacion = models.DateField(verbose_name="Fecha de Instalación")
    estado = models.BooleanField(default=True, verbose_name="Activo")
    
    class Meta:
        verbose_name = "Sensor"
        verbose_name_plural = "Sensores"
    
    def __str__(self):
        return f"{self.codigo} - {self.get_tipo_display()} ({self.equipo.codigo})"

class LecturaSensor(models.Model):
    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name='lecturas', verbose_name="Sensor")
    fecha_hora = models.DateTimeField(default=timezone.now, verbose_name="Fecha y Hora de Lectura")
    valor = models.DecimalField(max_digits=10, decimal_places=4, verbose_name="Valor Leído")
    estado = models.CharField(max_length=20, choices=[
        ('normal', 'Normal'),
        ('advertencia', 'Advertencia'),
        ('critico', 'Crítico'),
        ('falla', 'Falla'),
    ], default='normal', verbose_name="Estado")
    
    class Meta:
        verbose_name = "Lectura de Sensor"
        verbose_name_plural = "Lecturas de Sensores"
        ordering = ['-fecha_hora']
        indexes = [
            models.Index(fields=['sensor', 'fecha_hora']),
        ]
    
    def __str__(self):
        return f"{self.sensor.codigo} - {self.valor} {self.sensor.unidad} - {self.fecha_hora}"

class OrdenTrabajo(models.Model):
    TIPO_MANTENIMIENTO_CHOICES = [
        ('preventivo', 'Preventivo'),
        ('correctivo', 'Correctivo'),
        ('predictivo', 'Predictivo'),
        ('emergencia', 'Emergencia'),
    ]
    
    PRIORIDAD_CHOICES = [
        ('baja', 'Baja'),
        ('media', 'Media'),
        ('alta', 'Alta'),
        ('critica', 'Crítica'),
    ]
    
    ESTADO_OT_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('programada', 'Programada'),
        ('en_progreso', 'En Progreso'),
        ('completada', 'Completada'),
        ('cancelada', 'Cancelada'),
    ]
    
    numero = models.CharField(max_length=20, unique=True, verbose_name="Número de OT")
    equipo = models.ForeignKey(Equipo, on_delete=models.CASCADE, verbose_name="Equipo")
    tipo = models.CharField(max_length=20, choices=TIPO_MANTENIMIENTO_CHOICES, verbose_name="Tipo de Mantenimiento")
    prioridad = models.CharField(max_length=20, choices=PRIORIDAD_CHOICES, verbose_name="Prioridad")
    fecha_solicitud = models.DateTimeField(default=timezone.now, verbose_name="Fecha de Solicitud")
    fecha_programada = models.DateField(verbose_name="Fecha Programada")
    fecha_inicio = models.DateTimeField(null=True, blank=True, verbose_name="Fecha de Inicio")
    fecha_fin = models.DateTimeField(null=True, blank=True, verbose_name="Fecha de Fin")
    estado = models.CharField(max_length=20, choices=ESTADO_OT_CHOICES, default='pendiente', verbose_name="Estado")
    descripcion = models.TextField(verbose_name="Descripción del Trabajo")
    causas = models.TextField(blank=True, null=True, verbose_name="Causas Identificadas")
    solucion = models.TextField(blank=True, null=True, verbose_name="Solución Aplicada")
    tecnico_asignado = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, 
                                         related_name='ots_asignadas', verbose_name="Técnico Asignado")
    horas_trabajo = models.DecimalField(max_digits=6, decimal_places=2, default=0, verbose_name="Horas de Trabajo")
    costo_materiales = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Costo de Materiales")
    costo_mano_obra = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Costo de Mano de Obra")
    costo_total = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Costo Total")
    observaciones = models.TextField(blank=True, null=True, verbose_name="Observaciones")
    
    class Meta:
        verbose_name = "Orden de Trabajo"
        verbose_name_plural = "Órdenes de Trabajo"
        ordering = ['-fecha_solicitud']
    
    def save(self, *args, **kwargs):
        # Calcular costo total
        self.costo_total = self.costo_materiales + self.costo_mano_obra
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"OT-{self.numero} - {self.equipo.codigo}"

class Falla(models.Model):
    TIPO_FALLA_CHOICES = [
        ('mecanica', 'Mecánica'),
        ('electrica', 'Eléctrica'),
        ('electronica', 'Electrónica'),
        ('hidraulica', 'Hidráulica'),
        ('neumatica', 'Neumática'),
        ('software', 'Software'),
        ('operativa', 'Operativa'),
    ]
    
    equipo = models.ForeignKey(Equipo, on_delete=models.CASCADE, verbose_name="Equipo")
    fecha_falla = models.DateTimeField(default=timezone.now, verbose_name="Fecha de la Falla")
    tipo = models.CharField(max_length=20, choices=TIPO_FALLA_CHOICES, verbose_name="Tipo de Falla")
    descripcion = models.TextField(verbose_name="Descripción de la Falla")
    impacto = models.CharField(max_length=20, choices=[
        ('leve', 'Leve'),
        ('moderado', 'Moderado'),
        ('grave', 'Grave'),
        ('critico', 'Crítico'),
    ], verbose_name="Impacto")
    tiempo_parada_horas = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="Tiempo de Parada (horas)")
    costo_reparacion = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Costo de Reparación")
    orden_trabajo = models.OneToOneField(OrdenTrabajo, on_delete=models.SET_NULL, null=True, blank=True, 
                                         verbose_name="Orden de Trabajo Asociada")
    
    class Meta:
        verbose_name = "Registro de Falla"
        verbose_name_plural = "Registros de Fallas"
        ordering = ['-fecha_falla']
    
    def __str__(self):
        return f"Falla {self.equipo.codigo} - {self.fecha_falla.strftime('%Y-%m-%d')}"

# Modelo existente Basedatos (para datos históricos)
class Basedatos(models.Model):
    id_pedido = models.CharField(max_length=10, primary_key=True)
    fecha_compra = models.DateField()
    hora_pedido = models.TimeField()
    dia_semana = models.CharField(max_length=15)
    categoria = models.CharField(max_length=20)
    producto = models.CharField(max_length=50)
    proveedor = models.CharField(max_length=50)
    precio_unitario_soles = models.DecimalField(max_digits=10, decimal_places=2)
    cantidad = models.IntegerField()
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    igv_18 = models.DecimalField(max_digits=10, decimal_places=2)
    total_pagar = models.DecimalField(max_digits=10, decimal_places=2)
    forma_pago = models.CharField(max_length=20)
    estado_pedido = models.CharField(max_length=20)
    cliente = models.CharField(max_length=50)
    distrito = models.CharField(max_length=50)
    vendedor = models.CharField(max_length=50)
    numero_factura = models.CharField(max_length=10)
    observaciones = models.CharField(max_length=100, blank=True, null=True)
    
    class Meta:
        db_table = 'basedatos'
        managed = False
    
    def __str__(self):
        return f"{self.id_pedido} - {self.cliente}"