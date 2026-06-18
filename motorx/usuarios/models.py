from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User
from django.core.validators import MinLengthValidator, RegexValidator

# --- PERFIL Y USUARIO ---

class Perfil(models.Model):
    # ROLES: Ajustados para el reporte de pruebas
    ROLES = [
        ('Administrador', 'Administrador'),
        ('Piloto', 'Piloto'),
        ('Mecánico', 'Mecánico'),
        ('Invitado', 'Invitado'),
    ]

    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    
    # VALIDACIÓN: Nombre (Min 2, Max 25) + Solo letras
    nombre = models.CharField(
        max_length=25, 
        validators=[
            MinLengthValidator(2, message="El nombre debe tener al menos 2 caracteres."),
            RegexValidator(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ ]+$', 'El nombre solo puede contener letras.')
        ]
    )
    
    # VALIDACIÓN: Apellidos (Min 4, Max 30) + Solo letras
    apellidos = models.CharField(
        max_length=30, 
        validators=[
            MinLengthValidator(4, message="El apellido debe tener al menos 4 caracteres."),
            RegexValidator(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ ]+$', 'El apellido solo puede contener letras.')
        ]
    )

    # VALIDACIÓN: Email único y límite de 50
    email = models.EmailField(max_length=50, unique=True)
    
    rol = models.CharField(max_length=20, choices=ROLES, default='Invitado')
    telefono = models.CharField(max_length=15, blank=True, null=True)
    direccion = models.TextField(blank=True, null=True)
    piloto_id = models.CharField(max_length=20, unique=True, null=True, blank=True)

    def __str__(self):
        return f"{self.nombre} {self.apellidos} - {self.rol}"

# Mantenemos esta clase por compatibilidad con tu DB actual, 
# pero recuerda que lo ideal es usar el modelo Perfil vinculado a User.
class Usuario(models.Model):
    id_usuario = models.AutoField(primary_key=True)
    username = models.CharField(max_length=100, db_column='Usuario')
    password = models.CharField(max_length=255, db_column='contraseña')
    rol = models.CharField(max_length=50, db_column='rol')
    # Añade estos dos para que coincidan con la DB y el HTML
    nombre = models.CharField(max_length=100, null=True, blank=True)
    apellidos = models.CharField(max_length=100, null=True, blank=True)

    class Meta:
        db_table = 'usuario'
        managed = False # Esto le dice a Django que tú manejas la tabla en Workbench
        
    def __str__(self):
        return f"{self.username} ({self.rol})"


class Mantenimiento(models.Model):
    TIPO_MANTENIMIENTO = [
        ('preventivo', 'Mantenimiento Preventivo'),
        ('correctivo', 'Mantenimiento Correctivo'),
        ('predictivo', 'Mantenimiento Predictivo'),
    ]
    
    ESTADO_CHOICES = [
        ('recibida', 'Recibida'),
        ('en_proceso', 'En Proceso'),
        ('esperando_repuestos', 'Esperando Repuestos'),
        ('finalizado', 'Finalizado'),
        ('cancelado', 'Cancelado'),
    ]
    
    id_mantenimiento = models.AutoField(primary_key=True)
    numero_orden = models.CharField(max_length=50, unique=True, blank=True, null=True, verbose_name='Número de orden')
    moto = models.ForeignKey('Inventario', null=True, blank=True, on_delete=models.SET_NULL, related_name='mantenimientos', verbose_name='Moto')
    descripcion = models.TextField(verbose_name='Descripción')
    tipo_mantenimiento = models.CharField(max_length=20, choices=TIPO_MANTENIMIENTO, verbose_name='Tipo de Mantenimiento')
    fecha_inicio = models.DateField(default=timezone.now, verbose_name='Fecha de ingreso')
    fecha_entrega_estimada = models.DateField(null=True, blank=True, verbose_name='Fecha estimada de entrega')
    fecha_fin = models.DateField(null=True, blank=True, verbose_name='Fecha de finalización')
    estado = models.CharField(max_length=30, choices=ESTADO_CHOICES, default='recibida', verbose_name='Estado')
    tecnico = models.CharField(max_length=100, blank=True, null=True, verbose_name='Técnico asignado')
    costo_estimado = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='Costo estimado')
    costo = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='Costo real')
    kilometraje_actual = models.PositiveIntegerField(default=0, verbose_name='Kilometraje actual')
    repuestos_faltantes = models.TextField(blank=True, null=True, verbose_name='Repuestos faltantes')
    acta_entrega = models.BooleanField(default=False, verbose_name='Acta de entrega generada')
    motivo_cancelacion = models.TextField(blank=True, null=True, verbose_name='Motivo de cancelación')
    observaciones = models.TextField(null=True, blank=True, verbose_name='Observaciones')
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')
    fecha_actualizacion = models.DateTimeField(auto_now=True, verbose_name='Última Actualización')
    
    class Meta:
        db_table = 'mantenimiento'
        ordering = ['-fecha_creacion']
        verbose_name = 'Mantenimiento'
        verbose_name_plural = 'Mantenimientos'
    
    def __str__(self):
        orden = self.numero_orden or f"MTO-{self.id_mantenimiento}"
        moto = self.moto.item if self.moto else 'Sin moto'
        return f"Orden {orden} - {moto} ({self.get_estado_display()})"


class MantenimientoHistorial(models.Model):
    mantenimiento = models.ForeignKey('Mantenimiento', on_delete=models.CASCADE, related_name='historial')
    usuario = models.CharField(max_length=100, verbose_name='Usuario')
    estado_anterior = models.CharField(max_length=30, choices=Mantenimiento.ESTADO_CHOICES)
    estado_nuevo = models.CharField(max_length=30, choices=Mantenimiento.ESTADO_CHOICES)
    comentario = models.TextField(blank=True, null=True, verbose_name='Comentario')
    fecha = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de cambio')

    class Meta:
        db_table = 'mantenimiento_historial'
        ordering = ['-fecha']
        verbose_name = 'Historial de Mantenimiento'
        verbose_name_plural = 'Historiales de Mantenimiento'

    def __str__(self):
        return f"{self.mantenimiento} - {self.get_estado_anterior_display()} → {self.get_estado_nuevo_display()}"


class MantenimientoFoto(models.Model):
    mantenimiento = models.ForeignKey('Mantenimiento', on_delete=models.CASCADE, related_name='fotos')
    imagen = models.FileField(upload_to='mantenimiento_fotos/', verbose_name='Foto')
    fecha_subida = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de subida')

    class Meta:
        db_table = 'mantenimiento_foto'
        verbose_name = 'Foto de Mantenimiento'
        verbose_name_plural = 'Fotos de Mantenimiento'

    def __str__(self):
        return f"Foto {self.id} - {self.mantenimiento}"


class Venta(models.Model):
    ESTADO_VENTA = [
        ('pendiente', 'Pendiente'),
        ('pagada', 'Pagada'),
        ('cancelada', 'Cancelada'),
    ]

    id_venta = models.AutoField(primary_key=True)
    cliente = models.CharField(max_length=120)
    producto = models.CharField(max_length=150)
    cantidad = models.PositiveIntegerField(default=1)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    fecha = models.DateField(default=timezone.now)
    estado = models.CharField(max_length=20, choices=ESTADO_VENTA, default='pendiente')
    observaciones = models.TextField(blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'venta'
        ordering = ['-fecha_creacion']
        verbose_name = 'Venta'
        verbose_name_plural = 'Ventas'

    def __str__(self):
        return f"Venta #{self.id_venta} - {self.producto} ({self.cliente})"


class Factura(models.Model):
    METODO_PAGO_CHOICES = [
        ('Efectivo', 'Efectivo'),
        ('Tarjeta', 'Tarjeta'),
        ('Transferencia', 'Transferencia'),
        ('Crédito', 'Crédito'),
    ]

    ESTADO_PAGO_CHOICES = [
        ('Pendiente', 'Pendiente'),
        ('Pagado', 'Pagado'),
        ('Cancelado', 'Cancelado'),
    ]

    id_factura = models.AutoField(primary_key=True)
    venta = models.OneToOneField(Venta, null=True, blank=True, on_delete=models.SET_NULL, related_name='factura')
    numero_factura = models.CharField(max_length=50, unique=True)
    cliente = models.CharField(max_length=120)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    descuento = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    metodo_pago = models.CharField(max_length=20, choices=METODO_PAGO_CHOICES, default='Efectivo')
    valor_recibido = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cambio = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    ultimos4 = models.CharField(max_length=4, blank=True, null=True)
    numero_aprobacion = models.CharField(max_length=50, blank=True, null=True)
    plazo_meses = models.PositiveSmallIntegerField(default=0)
    tasa_interes = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    amortizacion = models.TextField(blank=True, null=True)
    justificacion_descuento = models.TextField(blank=True, null=True)
    estado_pago = models.CharField(max_length=20, choices=ESTADO_PAGO_CHOICES, default='Pendiente')
    fecha = models.DateField(default=timezone.now)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'factura'
        ordering = ['-fecha_creacion']
        verbose_name = 'Factura'
        verbose_name_plural = 'Facturas'

    def __str__(self):
        return f"Factura {self.numero_factura} - {self.cliente}"


class Inventario(models.Model):
    CATEGORIA_CHOICES = [
        ('moto', 'Moto'),
        ('repuesto_motor', 'Repuesto motor'),
        ('frenos', 'Frenos'),
        ('llantas', 'Llantas'),
        ('aceites', 'Aceites'),
        ('accesorios', 'Accesorios'),
        ('otros', 'Otros'),
    ]

    ESTADO_INVENTARIO = [
        ('disponible', 'Disponible'),
        ('bajo_stock', 'Bajo Stock'),
        ('agotado', 'Agotado'),
    ]

    id_inventario = models.AutoField(primary_key=True)
    sku = models.CharField(max_length=50, unique=True, blank=True, null=True, verbose_name='SKU')
    item = models.CharField(max_length=150, verbose_name='Nombre del producto')
    categoria = models.CharField(max_length=50, choices=CATEGORIA_CHOICES, blank=True, null=True, verbose_name='Categoría')
    marca = models.CharField(max_length=100, blank=True, null=True, verbose_name='Marca')
    precio_costo = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='Precio de costo')
    precio_venta = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='Precio de venta')
    cantidad = models.PositiveIntegerField(default=0, verbose_name='Cantidad')
    ubicacion = models.CharField(max_length=120, blank=True, null=True, verbose_name='Ubicación')
    stock_minimo = models.PositiveIntegerField(default=1, verbose_name='Stock mínimo')
    estado = models.CharField(max_length=20, choices=ESTADO_INVENTARIO, default='disponible', verbose_name='Estado')
    imagen = models.FileField(upload_to='inventario/', blank=True, null=True, verbose_name='Imagen')
    fecha_creacion = models.DateTimeField(auto_now_add=True, null=True, verbose_name='Fecha de creación')
    fecha_actualizacion = models.DateTimeField(auto_now=True, verbose_name='Última actualización')
    notas = models.TextField(blank=True, null=True, verbose_name='Notas')

    class Meta:
        db_table = 'inventario'
        ordering = ['-fecha_actualizacion']
        verbose_name = 'Inventario'
        verbose_name_plural = 'Inventarios'

    def __str__(self):
        return f"{self.item} ({self.cantidad})"