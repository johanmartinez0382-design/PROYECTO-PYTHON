from django.urls import path, include
from . import views
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin


urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('login/', views.iniciar_sesion, name='login'),
    path('registro/', views.registro, name='registro'),
   
    path('dashboard/', views.dashboard, name='dashboard'),
    path('logout/', views.cerrar_sesion, name='logout'),
    
    # Usuarios
    path('usuarios/', views.listar_usuarios, name='listar_usuarios'),
    path('usuarios/registrar/', views.mostrar_registro_usuario, name='mostrar_registro_usuario'),
    path('usuarios/guardar/', views.registrar_usuario, name='registrar_usuario'),
    path('usuarios/editar/<int:id_usuario>/', views.pre_editar_usuario, name='pre_editar_usuario'),
    path('usuarios/actualizar/', views.editar_usuario, name='editar_usuario'),
    path('usuarios/eliminar/<int:id_usuario>/', views.eliminar_usuario, name='eliminar_usuario'),
    path('usuarios/exportar-pdf/', views.exportar_usuarios_pdf, name='exportar_usuarios_pdf'),
    path('usuarios/carga-masiva/', views.carga_masiva_usuarios, name='carga_masiva_usuarios'),
    path('analisis/', views.analisis_usuarios, name='analisis_usuarios'),

    # Mantenimiento
    path('mantenimiento/', views.listar_mantenimientos, name='listar_mantenimientos'),
    path('mantenimiento/demo/', views.generar_mantenimientos_demo, name='generar_mantenimientos_demo'),
    path('mantenimiento/crear/', views.crear_mantenimiento, name='crear_mantenimiento'),
    path('mantenimiento/<int:id_mantenimiento>/editar/', views.editar_mantenimiento, name='editar_mantenimiento'),
    path('mantenimiento/<int:id_mantenimiento>/detalle/', views.ver_mantenimiento, name='ver_mantenimiento'),
    path('mantenimiento/<int:id_mantenimiento>/cancelar/', views.cancelar_mantenimiento, name='cancelar_mantenimiento'),
    path('mantenimiento/<int:id_mantenimiento>/eliminar/', views.eliminar_mantenimiento, name='eliminar_mantenimiento'),

    # Ventas
    path('ventas/', views.listar_ventas, name='listar_ventas'),
    path('ventas/crear/', views.crear_venta, name='crear_venta'),
    path('ventas/<int:id_venta>/editar/', views.editar_venta, name='editar_venta'),
    path('ventas/<int:id_venta>/detalle/', views.ver_venta, name='ver_venta'),
    path('ventas/<int:id_venta>/facturar/', views.facturar_venta, name='facturar_venta'),
    path('ventas/<int:id_venta>/eliminar/', views.eliminar_venta, name='eliminar_venta'),

    # Facturación
    path('facturas/', views.listar_facturas, name='listar_facturas'),
    path('facturas/<int:id_factura>/detalle/', views.ver_factura, name='ver_factura'),

    # Inventario
    path('inventario/', views.listar_inventario, name='listar_inventario'),
    path('inventario/crear/', views.crear_inventario, name='crear_inventario'),
    path('inventario/importar/', views.importar_inventario, name='importar_inventario'),
    path('inventario/plantilla/', views.descargar_plantilla_inventario, name='descargar_plantilla_inventario'),
    path('inventario/<int:id_inventario>/editar/', views.editar_inventario, name='editar_inventario'),
    path('inventario/<int:id_inventario>/detalle/', views.ver_inventario, name='ver_inventario'),
    path('inventario/<int:id_inventario>/eliminar/', views.eliminar_inventario, name='eliminar_inventario'),


    
    

    path('mantenimiento/estadisticas/', views.dashboard_mantenimiento, name='dashboard_mtto'),


   

    

    
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    