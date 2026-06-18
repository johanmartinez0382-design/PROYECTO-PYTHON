from django.contrib import admin
from .models import Factura, Mantenimiento, MantenimientoFoto, MantenimientoHistorial, Perfil, Usuario, Venta, Inventario

# Register your models here.

@admin.register(Mantenimiento)
class MantenimientoAdmin(admin.ModelAdmin):
    list_display = ('id_mantenimiento', 'tipo_mantenimiento', 'estado', 'tecnico', 'fecha_inicio', 'costo')
    list_filter = ('tipo_mantenimiento', 'estado', 'fecha_inicio')
    search_fields = ('descripcion', 'tecnico')
    fieldsets = (
        ('Información General', {
            'fields': ('tipo_mantenimiento', 'descripcion', 'estado')
        }),
        ('Fechas', {
            'fields': ('fecha_inicio', 'fecha_fin')
        }),
        ('Detalles', {
            'fields': ('tecnico', 'costo', 'observaciones')
        }),
        ('Metadatos', {
            'fields': ('fecha_creacion', 'fecha_actualizacion'),
            'classes': ('collapse',)
        }),
    )
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion')
    ordering = ('-fecha_creacion',)

@admin.register(Venta)
class VentaAdmin(admin.ModelAdmin):
    list_display = ('id_venta', 'cliente', 'producto', 'cantidad', 'total', 'estado', 'fecha')
    list_filter = ('estado', 'fecha')
    search_fields = ('cliente', 'producto')

@admin.register(Inventario)
class InventarioAdmin(admin.ModelAdmin):
    list_display = ('id_inventario', 'item', 'categoria', 'cantidad', 'stock_minimo', 'estado', 'fecha_actualizacion')
    list_filter = ('estado', 'categoria')
    search_fields = ('item', 'categoria')

@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'telefono', 'direccion')
    search_fields = ('usuario__username', 'telefono')

@admin.register(Factura)
class FacturaAdmin(admin.ModelAdmin):
    list_display = ('numero_factura', 'cliente', 'metodo_pago', 'total', 'estado_pago', 'fecha')
    list_filter = ('metodo_pago', 'estado_pago', 'fecha')
    search_fields = ('numero_factura', 'cliente')


@admin.register(MantenimientoFoto)
class MantenimientoFotoAdmin(admin.ModelAdmin):
    list_display = ('id', 'mantenimiento', 'fecha_subida')
    readonly_fields = ('fecha_subida',)


@admin.register(MantenimientoHistorial)
class MantenimientoHistorialAdmin(admin.ModelAdmin):
    list_display = ('mantenimiento', 'usuario', 'estado_anterior', 'estado_nuevo', 'fecha')
    readonly_fields = ('fecha',)


@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    list_display = ('id_usuario', 'username', 'rol')
    list_filter = ('rol',)
    search_fields = ('username',)

