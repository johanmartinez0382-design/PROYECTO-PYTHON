from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.db import transaction
from django.contrib.auth.models import User
from datetime import date, datetime
from django.db.models import Sum, Q
from decimal import Decimal
import csv
import io
import openpyxl
from xhtml2pdf import pisa
from django.db.models import Count, Sum
import json

# IMPORTACIONES CRÍTICAS
from .models import Usuario, Mantenimiento, MantenimientoFoto, MantenimientoHistorial, Factura, Venta, Inventario

from django.http import HttpResponse
from django.template.loader import get_template
# from xhtml2pdf import pisa  # Comentado temporalmente para evitar dependencia de Rust
# import pandas as pd  # Comentado para permitir server startup
from django.db.models import Count
import json


def registro(request):
    if request.method == 'POST':
        # 1. Capturar datos del formulario
        nombre = request.POST.get('first_name')
        apellido = request.POST.get('last_name')
        correo = request.POST.get('email')
        usuario_slug = request.POST.get('username')
        clave = request.POST.get('password')
        confirmar = request.POST.get('confirm_password')

        # 2. Validaciones básicas
        if clave != confirmar:
            messages.error(request, "Las contraseñas no coinciden.")
            return render(request, 'usuarios/registro.html')

        if User.objects.filter(username=usuario_slug).exists():
            messages.error(request, "El nombre de usuario ya existe.")
            return render(request, 'usuarios/registro.html')

        try:
            # USAR TRANSACCIONES: Si falla uno, no se guarda ninguno
            with transaction.atomic():
                # 3. Guardar en la tabla de Django (auth_user)
                nuevo_user_django = User.objects.create_user(
                    username=usuario_slug,
                    email=correo,
                    password=clave,
                    first_name=nombre,
                    last_name=apellido
                )

                # 4. Guardar en TU tabla personalizada (Usuario)
                # Ajusta los nombres de los campos según tu modelo 'Usuario'
                Usuario.objects.create(
                    username=usuario_slug,  # Se mapea a la columna 'Usuario'
                    password=clave,           # Se mapea a la columna 'contraseña'
                    rol='cliente'             # Se mapea a la columna 'rol'
                )

                messages.success(request, f"¡Bienvenido {nombre}! Cuenta creada correctamente.")
                return redirect('login')

        except Exception as e:
            messages.error(request, f"Error al registrar: {e}")
            return render(request, 'registro.html')

    return render(request, 'registro.html')

def inicio(request):
    return render(request, 'inicio.html')

def menu(request):
    return render(request, 'menu.html')
# --- LOGIN ---
def iniciar_sesion(request):
    if request.method == 'POST':
        nombre_usu = request.POST.get('username')
        clave = request.POST.get('password')
        usuario_db = Usuario.objects.filter(username__iexact=nombre_usu, password=clave).first()
        if usuario_db:
            request.session['usuario_id'] = usuario_db.id_usuario
            request.session['usuario_nombre'] = usuario_db.username
            request.session['usuario_rol'] = usuario_db.rol # Guardamos el rol (admin, empleado, cliente)
            return redirect('dashboard')
        messages.error(request, "Usuario o contraseña incorrectos")
    return render(request, 'login.html')

# --- DASHBOARD (EL TABLERO) ---

def dashboard(request):
    # Verificación de seguridad: solo usuarios con sesión activa
    if 'usuario_id' not in request.session:
        return redirect('login')

    # --- 1. KPI PRINCIPAL ---
    total_usuarios = Usuario.objects.count()

    # --- 2. DISTRIBUCIÓN DE USUARIOS POR ROL (Gráfico) ---
    # Agrupamos por el campo 'rol' y contamos cuántos hay de cada uno
    usuarios_por_rol = Usuario.objects.values('rol').annotate(total=Count('id_usuario'))
    
    # Preparamos las listas para Chart.js u otros scripts de frontend
    labels_user = [str(item['rol']).capitalize() for item in usuarios_por_rol]
    valores_user = [item['total'] for item in usuarios_por_rol]

    context = {
        'total_usuarios': total_usuarios,
        
        # Datos convertidos a JSON para los gráficos del template
        'labels_json': json.dumps(labels_user),
        'valores_json': json.dumps(valores_user),
    }

    return render(request, 'dashboard.html', context)
def cerrar_sesion(request):
    request.session.flush()
    return redirect('login')





# --- MÓDULO USUARIOS ---
def listar_usuarios(request):
    # 1. Verificación de seguridad
    if 'usuario_id' not in request.session:
        return redirect('login')

    # 2. Obtener todos los usuarios inicialmente
    usuarios = Usuario.objects.all()

    # 3. Capturar criterios de búsqueda desde el GET (los "name" del HTML)
    q = request.GET.get('q', '')      # Nombre de usuario
    rol = request.GET.get('rol', '')  # Rol seleccionado

    # 4. Aplicar filtros si existen
    if q:
        # Filtra si el username contiene el texto (sin importar mayúsculas)
        usuarios = usuarios.filter(username__icontains=q)
    
    if rol:
        # Filtra exactamente por el rol seleccionado
        usuarios = usuarios.filter(rol__iexact=rol)

    # 5. Ordenar por ID para que los nuevos salgan arriba
    usuarios = usuarios.order_by('-id_usuario')

    # 6. Enviar datos al template
    data = {
        'usuarios': usuarios,
        'query_q': q,     # Opcional: para mantener el texto en el buscador
        'query_rol': rol  # Opcional: para mantener la selección del rol
    }
    
    return render(request, 'usuarios/listar.html', data)

def mostrar_registro_usuario(request):
    if 'usuario_id' not in request.session: 
        return redirect('login')
    return render(request, 'usuarios/registrar.html')

def registrar_usuario(request):
    if request.method == 'POST':
        nombre_usu = request.POST['usuario']
        clave = request.POST['contraseña']
        rol_usu = request.POST.get('rol') # <--- AGREGADO: Captura el rol del select
        
        # Inserción directa en MariaDB
        Usuario.objects.create(
            username=nombre_usu,
            password=clave, # Sin encriptar por requerimiento del usuario
            rol=rol_usu     # <--- AGREGADO: Se guarda el rol en la DB
        )
        return redirect('listar_usuarios')
    return redirect('mostrar_registro_usuario')

def pre_editar_usuario(request, id_usuario): 
    if 'usuario_id' not in request.session: 
        return redirect('login')
    
    usuario = Usuario.objects.get(id_usuario=id_usuario)
    data = {'usuario': usuario}
    return render(request, 'usuarios/editar.html', data)

def editar_usuario(request):
    if request.method == 'POST':
        id = request.POST['id_usuario']
        nombre_usu = request.POST['usuario']
        clave = request.POST['contraseña']
        rol = request.POST['rol']
        
        usuario = Usuario.objects.get(id_usuario=id)
        usuario.username = nombre_usu
        usuario.password = clave
        usuario.rol = rol
        usuario.save() # Guarda los cambios en MariaDB
        
    return redirect('listar_usuarios')
def eliminar_usuario(request, id_usuario):
    if 'usuario_id' not in request.session: 
        return redirect('login')
        
    usuario = get_object_or_404(Usuario, id_usuario=id_usuario)
    
    # Eliminamos al usuario directamente ya que no manejas la tabla de reservas
    usuario.delete()
    
    return redirect('listar_usuarios')


def exportar_usuarios_pdf(request):
    # 1. Seguridad
    if 'usuario_id' not in request.session:
        return redirect('login')

    # 2. Capturar datos
    rol_session = request.session.get('usuario_rol', 'Empleado').capitalize()
    nombre_session = request.session.get('usuario_nombre', 'Usuario')
    generado_por = f"{rol_session}: {nombre_session}"

    # 3. Filtros
    usuarios = Usuario.objects.all()
    q = request.GET.get('q')
    rol_f = request.GET.get('rol')

    if q:
        usuarios = usuarios.filter(username__icontains=q)
    if rol_f:
        usuarios = usuarios.filter(rol__iexact=rol_f)

    # 4. Contexto
    data = {
        'usuarios': usuarios,
        'fecha': timezone.now(),
        'generado_por': generado_por,
        'empresa': 'MotorX Evolution' # Ajustado al nombre del proyecto
    }
    
    # 5. Renderizar
    template = get_template('usuarios/pdf_usuarios.html')
    html = template.render(data)
    
    # 6. Respuesta PDF
    response = HttpResponse(content_type='application/pdf')
    fecha_str = timezone.now().strftime("%d-%m-%Y")
    response['Content-Disposition'] = f'attachment; filename="reporte_usuarios_{fecha_str}.pdf"'
    
    # Ahora pisa será reconocido
    pisa_status = pisa.CreatePDF(html, dest=response)
    
    if pisa_status.err:
        return HttpResponse('Ocurrió un error al generar el PDF', status=500)
        
    return response

def carga_masiva_usuarios(request):
    if request.method == 'POST' and request.FILES.get('archivo_excel'):
        archivo = request.FILES['archivo_excel']
        try:
            df = pd.read_excel(archivo)
            usuarios_nuevos = []
            
            for index, row in df.iterrows():
                usuarios_nuevos.append(Usuario(
                    username=row['usuario'], # Se mapea a db_column='Usuario'
                    password=row['password'], # Se mapea a db_column='contraseña'
                    rol=row['rol'].lower()
                ))
            
            Usuario.objects.bulk_create(usuarios_nuevos)
            messages.success(request, f"¡Se cargaron {len(usuarios_nuevos)} usuarios correctamente!")
            return redirect('listar_usuarios')
            
        except Exception as e:
            messages.error(request, f"Error al procesar el archivo: {e}")
            
    return render(request, 'usuarios/carga_masiva_usuarios.html')

def analisis_usuarios(request):
    # Verificación de sesión igual a tu vista de referencia
    if 'usuario_id' not in request.session:
        return redirect('login')

    # Consulta: Contar usuarios por rol
    conteo = Usuario.objects.values('rol').annotate(total=Count('id_usuario')).order_by('-total')

    # Preparamos los datos como listas simples
    labels = [item['rol'].capitalize() for item in conteo]
    valores = [item['total'] for item in conteo]

    data = {
        'labels_json': json.dumps(labels), # Convertimos a JSON para evitar errores en JS
        'valores_json': json.dumps(valores),
        'total_usuarios': Usuario.objects.count(),
        'roles_detalle': conteo # Para mostrar una tabla informativa
    }
    
    return render(request, 'usuarios/estadisticas.html', data)


# --- MÓDULO MANTENIMIENTO (CRUD) ---

def listar_mantenimientos(request):
    """Listar todos los mantenimientos registrados"""
    if 'usuario_id' not in request.session:
        return redirect('login')
    
    mantenimientos = Mantenimiento.objects.all().order_by('-fecha_creacion')
    
    # Filtros opcionales
    estado = request.GET.get('estado', '')
    tipo_mto = request.GET.get('tipo', '')
    
    if estado:
        mantenimientos = mantenimientos.filter(estado=estado)
    if tipo_mto:
        mantenimientos = mantenimientos.filter(tipo_mantenimiento=tipo_mto)
    
    data = {
        'mantenimientos': mantenimientos,
        'estados': Mantenimiento.ESTADO_CHOICES,
        'tipos': Mantenimiento.TIPO_MANTENIMIENTO,
        'filtro_estado': estado,
        'filtro_tipo': tipo_mto,
    }
    
    return render(request, 'mantenimiento/listar.html', data)


def _crear_historial_mantenimiento(mantenimiento, usuario, estado_anterior, estado_nuevo, comentario=''):
    MantenimientoHistorial.objects.create(
        mantenimiento=mantenimiento,
        usuario=usuario,
        estado_anterior=estado_anterior,
        estado_nuevo=estado_nuevo,
        comentario=comentario or '',
    )


def crear_mantenimiento(request):
    """Mostrar formulario para crear nuevo mantenimiento"""
    if 'usuario_id' not in request.session:
        return redirect('login')

    motos = Inventario.objects.filter(categoria='moto').order_by('item')
    tecnicos = Usuario.objects.exclude(rol__iexact='cliente').order_by('username')
    minimo_descripcion = 10

    if request.method == 'POST':
        try:
            tipo_mantenimiento = request.POST.get('tipo_mantenimiento')
            descripcion = request.POST.get('descripcion', '').strip()
            moto_id = request.POST.get('moto_id')
            tecnico = request.POST.get('tecnico')
            fecha_inicio = request.POST.get('fecha_inicio')
            fecha_entrega_estimada = request.POST.get('fecha_entrega_estimada')
            costo_estimado = Decimal(request.POST.get('costo_estimado', '0') or '0')
            kilometraje_actual = int(request.POST.get('kilometraje_actual', '0') or '0')
            observaciones = request.POST.get('observaciones', '').strip()

            if not tipo_mantenimiento:
                raise ValueError('El tipo de mantenimiento es obligatorio.')
            if not descripcion or len(descripcion) < minimo_descripcion or len(descripcion) > 500:
                raise ValueError('La descripción debe tener entre 10 y 500 caracteres.')
            if not tecnico:
                raise ValueError('El técnico asignado es obligatorio.')
            if not moto_id:
                raise ValueError('Debe seleccionar una moto registrada.')
            if not fecha_inicio:
                raise ValueError('La fecha de ingreso es obligatoria.')

            fecha_inicio = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            if fecha_inicio > timezone.now().date():
                raise ValueError('La fecha de ingreso no puede ser futura.')
            if fecha_entrega_estimada:
                fecha_entrega_estimada = datetime.strptime(fecha_entrega_estimada, '%Y-%m-%d').date()
                if fecha_entrega_estimada <= fecha_inicio:
                    raise ValueError('La fecha estimada de entrega debe ser posterior a la fecha de ingreso.')
            else:
                raise ValueError('La fecha estimada de entrega es obligatoria.')
            if kilometraje_actual < 0:
                raise ValueError('El kilometraje actual debe ser un número positivo.')

            moto = get_object_or_404(Inventario, id_inventario=moto_id)
            if moto.cantidad < 0:
                raise ValueError('La moto seleccionada no tiene stock válido.')

            mantenimiento = Mantenimiento.objects.create(
                numero_orden='',
                moto=moto,
                descripcion=descripcion,
                tipo_mantenimiento=tipo_mantenimiento,
                fecha_inicio=fecha_inicio,
                fecha_entrega_estimada=fecha_entrega_estimada,
                estado='recibida',
                tecnico=tecnico,
                costo_estimado=costo_estimado,
                costo=0,
                kilometraje_actual=kilometraje_actual,
                observaciones=observaciones or None,
            )
            mantenimiento.numero_orden = f"MTO-{timezone.now().strftime('%Y%m%d')}-{mantenimiento.id_mantenimiento:04d}"
            mantenimiento.save()
            _crear_historial_mantenimiento(mantenimiento, request.session.get('usuario_nombre', 'Sistema'), 'N/A', 'recibida', 'Orden creada')

            messages.success(request, f"✓ Mantenimiento registrado correctamente (Orden {mantenimiento.numero_orden})")
            return redirect('listar_mantenimientos')
        except Exception as e:
            messages.error(request, f"✗ Error al crear el mantenimiento: {e}")

    data = {
        'tipos': Mantenimiento.TIPO_MANTENIMIENTO,
        'motos': motos,
        'tecnicos': tecnicos,
        'minimo_descripcion': 10,
        'today': timezone.now().date().strftime('%Y-%m-%d'),
    }
    return render(request, 'mantenimiento/crear.html', data)


def editar_mantenimiento(request, id_mantenimiento):
    """Mostrar formulario para editar mantenimiento"""
    if 'usuario_id' not in request.session:
        return redirect('login')

    mantenimiento = get_object_or_404(Mantenimiento, id_mantenimiento=id_mantenimiento)
    motos = Inventario.objects.filter(categoria='moto').order_by('item')
    tecnicos = Usuario.objects.exclude(rol__iexact='cliente').order_by('username')
    rol_usuario = request.session.get('usuario_rol', '').lower()

    if request.method == 'POST':
        try:
            descripcion = request.POST.get('descripcion', '').strip()
            tipo_mantenimiento = request.POST.get('tipo_mantenimiento')
            moto_id = request.POST.get('moto_id')
            tecnico = request.POST.get('tecnico')
            fecha_inicio = request.POST.get('fecha_inicio')
            fecha_entrega_estimada = request.POST.get('fecha_entrega_estimada')
            fecha_fin = request.POST.get('fecha_fin')
            nuevo_estado = request.POST.get('estado')
            costo_estimado = Decimal(request.POST.get('costo_estimado', '0') or '0')
            costo_real = Decimal(request.POST.get('costo', '0') or '0')
            kilometraje_actual = int(request.POST.get('kilometraje_actual', '0') or '0')
            repuestos = request.POST.get('repuestos_faltantes', '').strip()
            observaciones = request.POST.get('observaciones', '').strip()
            motivo_cancelacion = request.POST.get('motivo_cancelacion', '').strip()

            if not descripcion or len(descripcion) < 10 or len(descripcion) > 500:
                raise ValueError('La descripción debe tener entre 10 y 500 caracteres.')
            if not tecnico:
                raise ValueError('El técnico asignado es obligatorio.')
            if moto_id:
                mantenimiento.moto = get_object_or_404(Inventario, id_inventario=moto_id)
            if not fecha_inicio:
                raise ValueError('La fecha de ingreso es obligatoria.')
            fecha_inicio = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            if fecha_inicio > timezone.now().date():
                raise ValueError('La fecha de ingreso no puede ser futura.')
            if fecha_entrega_estimada:
                fecha_entrega_estimada = datetime.strptime(fecha_entrega_estimada, '%Y-%m-%d').date()
                if fecha_entrega_estimada <= fecha_inicio:
                    raise ValueError('La fecha estimada de entrega debe ser posterior a la fecha de ingreso.')
            if fecha_fin:
                fecha_fin = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
                if fecha_fin < fecha_inicio:
                    raise ValueError('La fecha de finalización no puede ser anterior a la fecha de ingreso.')

            if nuevo_estado == 'en_proceso' and not (_es_administrador(request.session.get('usuario_rol')) or _es_mecanico(request.session.get('usuario_rol'))):
                raise ValueError('Solo un mecánico o administrador puede pasar a En Proceso.')
            if nuevo_estado == 'esperando_repuestos' and not repuestos:
                raise ValueError('Debe indicar los repuestos faltantes para cambiar a Esperando Repuestos.')
            if nuevo_estado == 'finalizado' and costo_real <= 0:
                raise ValueError('El costo real es obligatorio para finalizar la orden.')
            if nuevo_estado == 'cancelado':
                if not _es_administrador(request.session.get('usuario_rol')):
                    raise ValueError('Solo el administrador puede cancelar una orden.')
                if not motivo_cancelacion:
                    raise ValueError('El motivo de cancelación es obligatorio.')

            if nuevo_estado != mantenimiento.estado:
                _crear_historial_mantenimiento(
                    mantenimiento,
                    request.session.get('usuario_nombre', 'Sistema'),
                    mantenimiento.estado,
                    nuevo_estado,
                    f"Cambio de estado solicitado: {observaciones or 'Sin comentario'}"
                )

            mantenimiento.descripcion = descripcion
            mantenimiento.tipo_mantenimiento = tipo_mantenimiento
            mantenimiento.fecha_inicio = fecha_inicio
            mantenimiento.fecha_entrega_estimada = fecha_entrega_estimada
            mantenimiento.fecha_fin = fecha_fin
            mantenimiento.estado = nuevo_estado
            mantenimiento.tecnico = tecnico
            mantenimiento.costo_estimado = costo_estimado
            mantenimiento.costo = costo_real
            mantenimiento.kilometraje_actual = kilometraje_actual
            mantenimiento.repuestos_faltantes = repuestos if nuevo_estado == 'esperando_repuestos' else ''
            mantenimiento.observaciones = observaciones or mantenimiento.observaciones
            mantenimiento.motivo_cancelacion = motivo_cancelacion if nuevo_estado == 'cancelado' else mantenimiento.motivo_cancelacion

            mantenimiento.save()

            uploaded_files = request.FILES.getlist('fotos')
            if uploaded_files:
                if len(uploaded_files) > 5:
                    raise ValueError('Solo se permiten hasta 5 imágenes por orden.')
                for imagen in uploaded_files:
                    if imagen.size > 5 * 1024 * 1024:
                        raise ValueError('Cada imagen no puede superar 5MB.')
                    if not imagen.name.lower().endswith(('.jpg', '.jpeg', '.png')):
                        raise ValueError('Solo se aceptan imágenes JPG o PNG.')
                    MantenimientoFoto.objects.create(mantenimiento=mantenimiento, imagen=imagen)

            messages.success(request, '✓ Mantenimiento actualizado correctamente')
            return redirect('ver_mantenimiento', id_mantenimiento=id_mantenimiento)
        except Exception as e:
            messages.error(request, f'✗ Error al actualizar: {e}')

    data = {
        'mantenimiento': mantenimiento,
        'tipos': Mantenimiento.TIPO_MANTENIMIENTO,
        'estados': Mantenimiento.ESTADO_CHOICES,
        'motos': motos,
        'tecnicos': tecnicos,
        'historial': mantenimiento.historial.all(),
        'fotos': mantenimiento.fotos.all(),
        'fecha_fin': mantenimiento.fecha_fin or timezone.now().date(),
    }
    return render(request, 'mantenimiento/editar.html', data)


def ver_mantenimiento(request, id_mantenimiento):
    """Ver detalles completos de un mantenimiento"""
    if 'usuario_id' not in request.session:
        return redirect('login')

    mantenimiento = get_object_or_404(Mantenimiento, id_mantenimiento=id_mantenimiento)
    data = {
        'mantenimiento': mantenimiento,
        'historial': mantenimiento.historial.all(),
        'fotos': mantenimiento.fotos.all(),
    }
    return render(request, 'mantenimiento/detalle.html', data)


def cancelar_mantenimiento(request, id_mantenimiento):
    if 'usuario_id' not in request.session:
        return redirect('login')

    if not _es_administrador(request.session.get('usuario_rol')):
        messages.error(request, 'Solo un administrador puede cancelar la orden.')
        return redirect('ver_mantenimiento', id_mantenimiento=id_mantenimiento)

    mantenimiento = get_object_or_404(Mantenimiento, id_mantenimiento=id_mantenimiento)
    if request.method == 'POST':
        motivo = request.POST.get('motivo_cancelacion', '').strip()
        if not motivo:
            messages.error(request, 'El motivo de cancelación es obligatorio.')
            return redirect('ver_mantenimiento', id_mantenimiento=id_mantenimiento)
        estado_anterior = mantenimiento.estado
        mantenimiento.estado = 'cancelado'
        mantenimiento.motivo_cancelacion = motivo
        mantenimiento.save()
        _crear_historial_mantenimiento(
            mantenimiento,
            request.session.get('usuario_nombre', 'Sistema'),
            estado_anterior,
            'cancelado',
            motivo
        )
        messages.success(request, '✓ Orden cancelada correctamente')
        return redirect('ver_mantenimiento', id_mantenimiento=id_mantenimiento)

    return render(request, 'mantenimiento/cancelar.html', {'mantenimiento': mantenimiento})


def generar_mantenimientos_demo(request):
    """Inserta datos de mantenimiento de ejemplo para pruebas."""
    if 'usuario_id' not in request.session:
        return redirect('login')

    muestras = [
        {
            'descripcion': 'Revisión general de frenos',
            'tipo_mantenimiento': 'preventivo',
            'fecha_inicio': timezone.now().date(),
            'estado': 'programado',
            'responsable': 'Equipo Técnico',
            'costo': 150.00,
            'observaciones': 'Planificado durante el fin de semana',
        },
        {
            'descripcion': 'Ajuste de cadena y cambio de aceite',
            'tipo_mantenimiento': 'preventivo',
            'fecha_inicio': timezone.now().date(),
            'estado': 'en_proceso',
            'responsable': 'Mecánico Pedro',
            'costo': 80.00,
            'observaciones': 'Servicio rápido',
        },
        {
            'descripcion': 'Reparación de suspensiones',
            'tipo_mantenimiento': 'correctivo',
            'fecha_inicio': timezone.now().date(),
            'estado': 'completado',
            'responsable': 'Taller Central',
            'costo': 220.00,
            'observaciones': 'Reemplazo de muelles y amortiguadores',
        },
    ]

    for registro in muestras:
        Mantenimiento.objects.create(**registro)

    messages.success(request, 'Se han creado 3 mantenimientos de prueba correctamente.')
    return redirect('listar_mantenimientos')


def listar_ventas(request):
    if 'usuario_id' not in request.session:
        return redirect('login')

    ventas = Venta.objects.all().order_by('-fecha_creacion')
    estado = request.GET.get('estado', '')
    cliente = request.GET.get('cliente', '')

    if estado:
        ventas = ventas.filter(estado=estado)
    if cliente:
        ventas = ventas.filter(cliente__icontains=cliente)

    data = {
        'ventas': ventas,
        'estados': Venta.ESTADO_VENTA,
        'filtro_estado': estado,
        'filtro_cliente': cliente,
    }

    return render(request, 'ventas/listar.html', data)


def _obtener_clientes_e_inventario():
    clientes = Usuario.objects.filter(rol__iexact='cliente').order_by('username')
    inventarios = Inventario.objects.filter(cantidad__gte=0).order_by('item')
    return clientes, inventarios


def _normalizar_rol(rol):
    return str(rol or '').strip().lower()


def _es_administrador(rol):
    return _normalizar_rol(rol) in ['administrador', 'admin']


def _es_mecanico(rol):
    return _normalizar_rol(rol) in ['mecánico', 'mecanico']


def _parse_decimal(value, default='0'):
    try:
        return Decimal(str(value or default))
    except Exception:
        return Decimal(str(default))


def crear_venta(request):
    if 'usuario_id' not in request.session:
        return redirect('login')

    clientes, inventarios = _obtener_clientes_e_inventario()
    default_validez = 15
    form_data = {
        'cliente': '',
        'item_id': '',
        'cantidad': '1',
        'precio_unitario': '0.00',
        'descuento': '0',
        'validez': str(default_validez),
        'observaciones': '',
        'estado': 'pendiente',
        'fecha': '',
    }

    if request.method == 'POST':
        form_data = {
            'cliente': request.POST.get('cliente', '').strip(),
            'item_id': request.POST.get('item_id', '').strip(),
            'cantidad': request.POST.get('cantidad', '1').strip(),
            'precio_unitario': request.POST.get('precio_unitario', '0').strip(),
            'descuento': request.POST.get('descuento', '0').strip(),
            'validez': request.POST.get('validez', str(default_validez)).strip(),
            'observaciones': request.POST.get('observaciones', '').strip(),
            'estado': request.POST.get('estado', 'pendiente'),
            'fecha': request.POST.get('fecha', ''),
        }

        try:
            if not form_data['cliente']:
                raise ValueError('Debe seleccionar o ingresar un cliente.')

            if not form_data['item_id']:
                raise ValueError('Debe seleccionar un producto válido.')

            # --- NUEVA VALIDACIÓN: Control de Fecha del Pasado ---
            if form_data['fecha']:
                fecha_seleccionada = datetime.strptime(form_data['fecha'], '%Y-%m-%d').date()
                if fecha_seleccionada < date.today():
                    raise ValueError('No se permiten registrar ventas ni cotizaciones con fechas anteriores a hoy.')

            inventario = get_object_or_404(Inventario, id_inventario=form_data['item_id'])
            cantidad = int(form_data['cantidad'] or '0')
            if cantidad < 1:
                raise ValueError('La cantidad debe ser al menos 1.')
            if cantidad > inventario.cantidad:
                raise ValueError('No puede superar el stock disponible.')

            precio_unitario = _parse_decimal(form_data['precio_unitario'], inventario.precio_venta)
            descuento = _parse_decimal(form_data['descuento'], '0')
            if descuento < 0:
                raise ValueError('El descuento no puede ser negativo.')
            if descuento > 30 and not _es_administrador(request.session.get('usuario_rol')):
                raise ValueError('Los descuentos mayores al 30% requieren aprobación del administrador.')

            subtotal = (precio_unitario * cantidad) * (Decimal('1') - descuento / Decimal('100'))
            iva = subtotal * Decimal('0.19')
            total = subtotal + iva
            validez = int(form_data['validez'] or str(default_validez))

            observaciones = form_data['observaciones']
            detalles_cotizacion = (
                f"Cotización válida por {validez} días. "
                f"Precio unitario: {precio_unitario:.2f}. "
                f"Descuento: {descuento:.2f}%. "
                f"Subtotal: {subtotal:.2f}. "
                f"IVA: {iva:.2f}."
            )
            if observaciones:
                observaciones = observaciones + ' ' + detalles_cotizacion
            else:
                observaciones = detalles_cotizacion

            venta_creada = Venta.objects.create(
                cliente=form_data['cliente'],
                producto=inventario.item,
                cantidad=cantidad,
                # Ajuste a entero para pesos COP (sustituye Decimal('0.01') por Decimal('1'))
                total=total.quantize(Decimal('1')),
                fecha=form_data['fecha'] or timezone.now().date(),
                estado=form_data['estado'],
                observaciones=observaciones,
            )

            inventario.cantidad = max(inventario.cantidad - cantidad, 0)
            if inventario.cantidad <= 0:
                inventario.estado = 'agotado'
            elif inventario.cantidad <= inventario.stock_minimo:
                inventario.estado = 'bajo_stock'
            else:
                inventario.estado = 'disponible'
            inventario.save()

            messages.success(request, '✓ Cotización creada correctamente. Inventario actualizado.')
            return redirect('listar_ventas')
        except Exception as e:
            messages.error(request, f'✗ Error al crear la cotización: {e}')

    return render(request, 'ventas/crear.html', {
        'estados': Venta.ESTADO_VENTA,
        'clientes': clientes,
        'inventarios': inventarios,
        'form_data': form_data,
        'default_validez': default_validez,
    })


def editar_venta(request, id_venta):
    if 'usuario_id' not in request.session:
        return redirect('login')

    venta = get_object_or_404(Venta, id_venta=id_venta)
    clientes, inventarios = _obtener_clientes_e_inventario()
    inventario_actual = Inventario.objects.filter(item=venta.producto).first()
    form_data = {
        'cliente': venta.cliente,
        'item_id': str(inventario_actual.id_inventario) if inventario_actual else '',
        'cantidad': str(venta.cantidad),
        'precio_unitario': str((venta.total / venta.cantidad) if venta.cantidad else '0.00'),
        'descuento': '0',
        'validez': '15',
        'observaciones': venta.observaciones or '',
        'estado': venta.estado,
        'fecha': venta.fecha.strftime('%Y-%m-%d') if venta.fecha else '',
    }

    if request.method == 'POST':
        form_data = {
            'cliente': request.POST.get('cliente', '').strip(),
            'item_id': request.POST.get('item_id', '').strip(),
            'cantidad': request.POST.get('cantidad', '1').strip(),
            'precio_unitario': request.POST.get('precio_unitario', '0').strip(),
            'descuento': request.POST.get('descuento', '0').strip(),
            'validez': request.POST.get('validez', '15').strip(),
            'observaciones': request.POST.get('observaciones', '').strip(),
            'estado': request.POST.get('estado', 'pendiente'),
            'fecha': request.POST.get('fecha', ''),
        }

        try:
            venta.cliente = form_data['cliente'] or venta.cliente
            venta.fecha = form_data['fecha'] or venta.fecha
            venta.estado = form_data['estado']
            venta.observaciones = form_data['observaciones'] or venta.observaciones

            precio_unitario = _parse_decimal(form_data['precio_unitario'], venta.total / venta.cantidad if venta.cantidad else '0')
            descuento = _parse_decimal(form_data['descuento'], '0')
            if descuento > 30 and not _es_administrador(request.session.get('usuario_rol')):
                raise ValueError('Los descuentos mayores al 30% requieren aprobación del administrador.')

            cantidad_nueva = int(form_data['cantidad'] or '1')
            if cantidad_nueva < 1:
                raise ValueError('La cantidad debe ser al menos 1.')

            inventario_nuevo = inventario_actual
            if form_data['item_id']:
                inventario_nuevo = get_object_or_404(Inventario, id_inventario=form_data['item_id'])
                venta.producto = inventario_nuevo.item

            if inventario_nuevo and cantidad_nueva > inventario_nuevo.cantidad + (venta.cantidad if inventario_nuevo == inventario_actual else 0):
                raise ValueError('No puede superar el stock disponible.')

            subtotal = (precio_unitario * cantidad_nueva) * (Decimal('1') - descuento / Decimal('100'))
            iva = subtotal * Decimal('0.19')
            total = subtotal + iva

            if inventario_actual and inventario_nuevo and inventario_actual != inventario_nuevo:
                inventario_actual.cantidad += venta.cantidad
                if inventario_actual.cantidad <= 0:
                    inventario_actual.estado = 'agotado'
                elif inventario_actual.cantidad <= inventario_actual.stock_minimo:
                    inventario_actual.estado = 'bajo_stock'
                else:
                    inventario_actual.estado = 'disponible'
                inventario_actual.save()

            if inventario_nuevo:
                ajuste = cantidad_nueva - venta.cantidad if inventario_nuevo == inventario_actual else cantidad_nueva
                inventario_nuevo.cantidad = max(inventario_nuevo.cantidad - ajuste, 0)
                if inventario_nuevo.cantidad <= 0:
                    inventario_nuevo.estado = 'agotado'
                elif inventario_nuevo.cantidad <= inventario_nuevo.stock_minimo:
                    inventario_nuevo.estado = 'bajo_stock'
                else:
                    inventario_nuevo.estado = 'disponible'
                inventario_nuevo.save()

            venta.cantidad = cantidad_nueva
            venta.total = total.quantize(Decimal('0.01'))
            venta.save()

            messages.success(request, '✓ Venta actualizada correctamente')
            return redirect('listar_ventas')
        except Exception as e:
            messages.error(request, f'✗ Error al actualizar la venta: {e}')

    return render(request, 'ventas/editar.html', {
        'venta': venta,
        'estados': Venta.ESTADO_VENTA,
        'clientes': clientes,
        'inventarios': inventarios,
        'form_data': form_data,
    })


def facturar_venta(request, id_venta):
    if 'usuario_id' not in request.session:
        return redirect('login')

    venta = get_object_or_404(Venta, id_venta=id_venta)
    
    # Validar si ya cuenta con factura previa
    if venta.estado == 'pagada' and hasattr(venta, 'factura'):
        messages.info(request, 'La venta ya tiene una factura asociada.')
        return redirect('ver_factura', id_factura=venta.factura.id_factura)

    if request.method == 'POST':
        try:
            metodo_pago = request.POST.get('metodo_pago', 'Efectivo')
            
            # Ajuste COP: _parse_decimal o conversión directa redondeada a enteros
            valor_recibido = Decimal(request.POST.get('valor_recibido', '0') or '0').quantize(Decimal('1'))
            descuento = Decimal(request.POST.get('descuento', '0') or '0')
            ultimos4 = request.POST.get('ultimos4', '').strip()
            numero_aprobacion = request.POST.get('numero_aprobacion', '').strip()
            plazo_meses = int(request.POST.get('plazo_meses', '0') or '0')
            tasa_interes = Decimal(request.POST.get('tasa_interes', '0') or '0')
            amortizacion = request.POST.get('amortizacion', '').strip()
            justificacion_descuento = request.POST.get('justificacion_descuento', '').strip()

            if descuento < 0 or descuento > 100:
                raise ValueError('El descuento debe estar entre 0 y 100%.')
            
            # Cálculo del total aplicando descuento (Redondeado a entero para COP)
            total_factura = (venta.total - (venta.total * descuento / Decimal('100'))).quantize(Decimal('1'))
            
            if total_factura < 0:
                raise ValueError('El total de la factura no puede ser negativo.')
            if metodo_pago != 'Crédito' and valor_recibido < total_factura:
                raise ValueError('El valor recibido no puede ser menor al total de la factura cuando no es crédito.')
            if metodo_pago == 'Tarjeta' and (not ultimos4 or len(ultimos4) != 4 or not ultimos4.isdigit()):
                raise ValueError('Debe ingresar los últimos 4 dígitos de la tarjeta.')
            if metodo_pago == 'Crédito' and plazo_meses <= 0:
                raise ValueError('Debe indicar los meses del plazo para crédito.')
            if metodo_pago == 'Crédito' and tasa_interes <= 0:
                raise ValueError('Debe indicar la tasa de interés para crédito.')

            # Cálculo de cambio (vueltas) en enteros COP
            cambio = (valor_recibido - total_factura).quantize(Decimal('1')) if valor_recibido > total_factura else Decimal('0')
            estado_pago = 'Pagado' if metodo_pago != 'Crédito' else 'Pendiente'
            numero_factura = f"F-{timezone.now().strftime('%Y%m%d')}-{venta.id_venta}"

            # Creación del registro en la base de datos
            factura_nueva = Factura.objects.create(
                venta=venta,
                numero_factura=numero_factura,
                cliente=venta.cliente,
                total=total_factura,
                descuento=descuento,
                metodo_pago=metodo_pago,
                valor_recibido=valor_recibido,
                cambio=cambio,
                ultimos4=ultimos4 if metodo_pago == 'Tarjeta' else '',
                numero_aprobacion=numero_aprobacion if metodo_pago in ['Tarjeta', 'Transferencia'] else '',
                plazo_meses=plazo_meses if metodo_pago == 'Crédito' else 0,
                tasa_interes=tasa_interes if metodo_pago == 'Crédito' else Decimal('0.00'),
                amortizacion=amortizacion if metodo_pago == 'Crédito' else '',
                justificacion_descuento=justificacion_descuento,
                estado_pago=estado_pago,
                fecha=timezone.now().date(),
            )

            # Actualizar estado de la venta madre
            venta.estado = 'pagada'
            venta.observaciones = (venta.observaciones or '') + f"\nFactura emitida: {numero_factura}"
            venta.save()

            messages.success(request, '✓ Factura generada correctamente.')
            return redirect('ver_factura', id_factura=factura_nueva.id_factura)
            
        except Exception as e:
            messages.error(request, f'✗ Error al generar factura: {e}')

    return render(request, 'ventas/facturar.html', {
        'venta': venta,
        'metodos_pago': Factura.METODO_PAGO_CHOICES,
    })


def listar_facturas(request):
    if 'usuario_id' not in request.session:
        return redirect('login')

    facturas = Factura.objects.select_related('venta').all()
    cliente = request.GET.get('cliente', '').strip()
    estado_pago = request.GET.get('estado_pago', '').strip()

    if cliente:
        facturas = facturas.filter(cliente__icontains=cliente)
    if estado_pago:
        facturas = facturas.filter(estado_pago=estado_pago)

    return render(request, 'facturacion/listar.html', {
        'facturas': facturas,
        'estado_pago_choices': Factura.ESTADO_PAGO_CHOICES,
        'filtro_cliente': cliente,
        'filtro_estado_pago': estado_pago,
    })


def ver_factura(request, id_factura):
    if 'usuario_id' not in request.session:
        return redirect('login')

    factura = get_object_or_404(Factura, id_factura=id_factura)
    return render(request, 'facturacion/detalle.html', {'factura': factura})


def ver_venta(request, id_venta):
    if 'usuario_id' not in request.session:
        return redirect('login')

    venta = get_object_or_404(Venta, id_venta=id_venta)
    return render(request, 'ventas/detalle.html', {'venta': venta})


def eliminar_venta(request, id_venta):
    if 'usuario_id' not in request.session:
        return redirect('login')

    venta = get_object_or_404(Venta, id_venta=id_venta)
    if request.method == 'POST':
        venta.delete()
        messages.success(request, f'✓ Venta {id_venta} eliminada correctamente')
        return redirect('listar_ventas')
    return render(request, 'ventas/confirmar_eliminar.html', {'venta': venta})


def listar_inventario(request):
    if 'usuario_id' not in request.session:
        return redirect('login')

    items = Inventario.objects.all().order_by('-fecha_actualizacion')
    estado = request.GET.get('estado', '')
    item = request.GET.get('item', '')

    if estado:
        items = items.filter(estado=estado)
    if item:
        items = items.filter(item__icontains=item)

    return render(request, 'inventario/listar.html', {
        'inventario': items,
        'estados': Inventario.ESTADO_INVENTARIO,
        'filtro_estado': estado,
        'filtro_item': item,
    })


def crear_inventario(request):
    if 'usuario_id' not in request.session:
        return redirect('login')

    form_data = {
        'sku': '',
        'item': '',
        'categoria': '',
        'marca': '',
        'precio_costo': '0.00',
        'precio_venta': '0.00',
        'cantidad': 0,
        'ubicacion': '',
        'stock_minimo': 1,
        'estado': 'disponible',
        'notas': '',
    }

    if request.method == 'POST':
        form_data = {
            'sku': request.POST.get('sku', '').strip(),
            'item': request.POST.get('item', '').strip(),
            'categoria': request.POST.get('categoria', '').strip(),
            'marca': request.POST.get('marca', '').strip(),
            'precio_costo': request.POST.get('precio_costo', '').strip(),
            'precio_venta': request.POST.get('precio_venta', '').strip(),
            'cantidad': request.POST.get('cantidad', '').strip(),
            'ubicacion': request.POST.get('ubicacion', '').strip(),
            'stock_minimo': request.POST.get('stock_minimo', '').strip(),
            'estado': request.POST.get('estado', 'disponible'),
            'notas': request.POST.get('notas', '').strip(),
        }
        imagen_file = request.FILES.get('imagen')

        try:
            if not form_data['item'] or len(form_data['item']) < 3 or len(form_data['item']) > 100:
                raise ValueError('Nombre del producto obligatorio entre 3 y 100 caracteres.')
            if not form_data['categoria']:
                raise ValueError('La categoría es obligatoria.')
            if not form_data['marca']:
                raise ValueError('La marca es obligatoria.')

            cantidad = int(form_data['cantidad'] or 0)
            stock_minimo = int(form_data['stock_minimo'] or 1)
            precio_costo = Decimal(form_data['precio_costo'] or '0')
            precio_venta = Decimal(form_data['precio_venta'] or '0')

            if precio_costo <= 0:
                raise ValueError('El precio de costo debe ser mayor que 0.')
            if precio_venta <= precio_costo:
                raise ValueError('El precio de venta debe ser mayor que el precio de costo.')
            if form_data['sku'] and Inventario.objects.filter(sku__iexact=form_data['sku']).exists():
                raise ValueError('El SKU ya existe en el sistema.')
            if imagen_file and not imagen_file.name.lower().endswith(('.jpg', '.jpeg', '.png')):
                raise ValueError('La imagen debe ser JPG o PNG.')

            Inventario.objects.create(
                sku=form_data['sku'] or None,
                item=form_data['item'],
                categoria=form_data['categoria'],
                marca=form_data['marca'],
                precio_costo=precio_costo,
                precio_venta=precio_venta,
                cantidad=cantidad,
                ubicacion=form_data['ubicacion'] or None,
                stock_minimo=stock_minimo,
                estado=form_data['estado'],
                notas=form_data['notas'] or None,
                imagen=imagen_file if imagen_file else None,
            )
            messages.success(request, '✓ Producto registrado correctamente')
            return redirect('listar_inventario')
        except ValueError as e:
            messages.error(request, f'✗ {e}')
        except Exception as e:
            messages.error(request, f'✗ Error al registrar el inventario: {e}')

    return render(request, 'inventario/crear.html', {
        'estados': Inventario.ESTADO_INVENTARIO,
        'categorias': Inventario.CATEGORIA_CHOICES,
        'form_data': form_data,
    })


def editar_inventario(request, id_inventario):
    if 'usuario_id' not in request.session:
        return redirect('login')

    item = get_object_or_404(Inventario, id_inventario=id_inventario)
    form_data = {
        'sku': item.sku or '',
        'item': item.item,
        'categoria': item.categoria or '',
        'marca': item.marca or '',
        'precio_costo': f'{item.precio_costo:.2f}',
        'precio_venta': f'{item.precio_venta:.2f}',
        'cantidad': item.cantidad,
        'ubicacion': item.ubicacion or '',
        'stock_minimo': item.stock_minimo,
        'estado': item.estado,
        'notas': item.notas or '',
    }

    if request.method == 'POST':
        form_data = {
            'sku': request.POST.get('sku', '').strip(),
            'item': request.POST.get('item', '').strip(),
            'categoria': request.POST.get('categoria', '').strip(),
            'marca': request.POST.get('marca', '').strip(),
            'precio_costo': request.POST.get('precio_costo', '').strip(),
            'precio_venta': request.POST.get('precio_venta', '').strip(),
            'cantidad': request.POST.get('cantidad', '').strip(),
            'ubicacion': request.POST.get('ubicacion', '').strip(),
            'stock_minimo': request.POST.get('stock_minimo', '').strip(),
            'estado': request.POST.get('estado'),
            'notas': request.POST.get('notas', '').strip(),
        }
        imagen_file = request.FILES.get('imagen')

        try:
            if not form_data['item'] or len(form_data['item']) < 3 or len(form_data['item']) > 100:
                raise ValueError('Nombre del producto obligatorio entre 3 y 100 caracteres.')
            if not form_data['categoria']:
                raise ValueError('La categoría es obligatoria.')
            if not form_data['marca']:
                raise ValueError('La marca es obligatoria.')

            cantidad = int(form_data['cantidad'] or 0)
            stock_minimo = int(form_data['stock_minimo'] or 1)
            precio_costo = Decimal(form_data['precio_costo'] or '0')
            precio_venta = Decimal(form_data['precio_venta'] or '0')

            if precio_costo <= 0:
                raise ValueError('El precio de costo debe ser mayor que 0.')
            if precio_venta <= precio_costo:
                raise ValueError('El precio de venta debe ser mayor que el precio de costo.')
            if form_data['sku'] and Inventario.objects.filter(sku__iexact=form_data['sku']).exclude(id_inventario=id_inventario).exists():
                raise ValueError('El SKU ya existe en el sistema.')
            if imagen_file and not imagen_file.name.lower().endswith(('.jpg', '.jpeg', '.png')):
                raise ValueError('La imagen debe ser JPG o PNG.')

            item.sku = form_data['sku'] or None
            item.item = form_data['item']
            item.categoria = form_data['categoria']
            item.marca = form_data['marca']
            item.precio_costo = precio_costo
            item.precio_venta = precio_venta
            item.cantidad = cantidad
            item.ubicacion = form_data['ubicacion'] or None
            item.stock_minimo = stock_minimo
            item.estado = form_data['estado']
            item.notas = form_data['notas'] or None
            if imagen_file:
                item.imagen = imagen_file
            item.save()
            messages.success(request, '✓ Producto actualizado correctamente')
            return redirect('listar_inventario')
        except ValueError as e:
            messages.error(request, f'✗ {e}')
        except Exception as e:
            messages.error(request, f'✗ Error al actualizar el inventario: {e}')

    return render(request, 'inventario/editar.html', {
        'item': item,
        'estados': Inventario.ESTADO_INVENTARIO,
        'categorias': Inventario.CATEGORIA_CHOICES,
        'form_data': form_data,
    })


def importar_inventario(request):
    if 'usuario_id' not in request.session:
        return redirect('login')

    resultado = None
    if request.method == 'POST':
        archivo = request.FILES.get('archivo')
        accion_existente = request.POST.get('accion_existente', 'ignore')

        if not archivo:
            messages.error(request, '✗ Debes seleccionar un archivo CSV o XLSX para importar.')
        elif archivo.name.lower().endswith('.csv'):
            tipo_archivo = 'csv'
        elif archivo.name.lower().endswith('.xlsx'):
            tipo_archivo = 'xlsx'
        else:
            messages.error(request, '✗ Formato no soportado. Solo archivos CSV y XLSX.')
            tipo_archivo = None

        if tipo_archivo:
            try:
                if tipo_archivo == 'csv':
                    contenido = archivo.read().decode('utf-8')
                    lector = csv.DictReader(io.StringIO(contenido))
                else:
                    libro = openpyxl.load_workbook(archivo, read_only=True, data_only=True)
                    hoja = libro.active
                    filas = list(hoja.values)
                    encabezados = [str(c).strip().lower() for c in filas[0]]
                    lector = [dict(zip(encabezados, [str(v).strip() if v is not None else '' for v in fila])) for fila in filas[1:]]

                columnas_requeridas = ['sku', 'item', 'categoria', 'marca', 'precio_costo', 'precio_venta', 'cantidad', 'stock_minimo', 'ubicacion', 'estado', 'notas']
                encabezados = [h.strip().lower() for h in (lector.fieldnames if tipo_archivo == 'csv' else encabezados or [])]

                if not all(col in encabezados for col in columnas_requeridas):
                    missing = [col for col in columnas_requeridas if col not in encabezados]
                    raise ValueError(f'Faltan columnas en el archivo: {", ".join(missing)}')

                procesados = 0
                omitidos = 0
                errores_archivo = []
                skus_vistos = set()
                categorias_disponibles = dict(Inventario.CATEGORIA_CHOICES)
                categorias_invertidas = {v.lower(): k for k, v in Inventario.CATEGORIA_CHOICES}
                estados_disponibles = dict(Inventario.ESTADO_INVENTARIO)
                estados_invertidos = {v.lower(): k for k, v in Inventario.ESTADO_INVENTARIO}

                for fila_idx, fila in enumerate(lector, start=2):
                    fila_data = {k.strip().lower(): (fila.get(k) or '').strip() for k in fila}
                    sku = fila_data.get('sku')
                    if not sku:
                        errores_archivo.append(f'Fila {fila_idx}: SKU es obligatorio.')
                        omitidos += 1
                        continue
                    if sku in skus_vistos:
                        errores_archivo.append(f'Fila {fila_idx}: SKU duplicado en el archivo.')
                        omitidos += 1
                        continue
                    skus_vistos.add(sku)

                    producto_existente = Inventario.objects.filter(sku__iexact=sku).first()
                    if producto_existente and accion_existente == 'ignore':
                        errores_archivo.append(f'Fila {fila_idx}: SKU ya existe en el sistema y se omitió.')
                        omitidos += 1
                        continue
                    item = producto_existente or Inventario()

                    try:
                        if not fila_data.get('item') or len(fila_data.get('item')) < 3:
                            raise ValueError('Nombre del producto inválido')
                        categoria = fila_data.get('categoria')
                        categoria_clave = categorias_disponibles.get(categoria) or categorias_invertidas.get(categoria.lower())
                        if not categoria_clave:
                            raise ValueError('Categoría inválida')
                        if not fila_data.get('marca'):
                            raise ValueError('Marca es obligatoria')

                        precio_costo = Decimal(fila_data.get('precio_costo') or '0')
                        precio_venta = Decimal(fila_data.get('precio_venta') or '0')
                        cantidad = int(fila_data.get('cantidad') or 0)
                        stock_minimo = int(fila_data.get('stock_minimo') or 1)

                        if precio_costo <= 0 or precio_venta <= precio_costo:
                            raise ValueError('Precios inválidos')

                        estado = fila_data.get('estado')
                        estado_clave = estados_disponibles.get(estado) or estados_invertidos.get(estado.lower()) or 'disponible'

                        item.sku = sku
                        item.item = fila_data.get('item')
                        item.categoria = categoria_clave
                        item.marca = fila_data.get('marca')
                        item.precio_costo = precio_costo
                        item.precio_venta = precio_venta
                        item.cantidad = cantidad
                        item.ubicacion = fila_data.get('ubicacion') or None
                        item.stock_minimo = stock_minimo
                        item.estado = estado_clave
                        item.notas = fila_data.get('notas') or None
                        item.save()
                        procesados += 1
                    except Exception as row_error:
                        errores_archivo.append(f'Fila {fila_idx}: {row_error}')
                        omitidos += 1

                resultado = {
                    'procesados': procesados,
                    'omitidos': omitidos,
                    'errores': errores_archivo,
                }

                if procesados and not errores_archivo:
                    messages.success(request, f'✓ Importación exitosa: {procesados} productos procesados.')
                    return redirect('listar_inventario')
                elif procesados:
                    messages.warning(request, f'Importación parcial: {procesados} procesados, {omitidos} omitidos.')
                else:
                    messages.error(request, '✗ No se importó ningún producto. Revisa los errores.')
            except Exception as e:
                messages.error(request, f'✗ Error al procesar el archivo: {e}')

    return render(request, 'inventario/importar.html', {
        'categorias': Inventario.CATEGORIA_CHOICES,
        'estados': Inventario.ESTADO_INVENTARIO,
        'resultado': resultado,
    })


def descargar_plantilla_inventario(request):
    headers = ['sku', 'item', 'categoria', 'marca', 'precio_costo', 'precio_venta', 'cantidad', 'stock_minimo', 'ubicacion', 'estado', 'notas']
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="inventario_plantilla.csv"'
    writer = csv.writer(response)
    writer.writerow(headers)
    writer.writerow(['SKU001', 'Pastilla de freno', 'frenos', 'Brembo', '10000.00', '12000.00', '20', '5', 'Bodega A', 'disponible', 'Repuesto para motos'])
    return response


def ver_inventario(request, id_inventario):
    if 'usuario_id' not in request.session:
        return redirect('login')

    item = get_object_or_404(Inventario, id_inventario=id_inventario)
    return render(request, 'inventario/detalle.html', {'item': item})


def eliminar_inventario(request, id_inventario):
    if 'usuario_id' not in request.session:
        return redirect('login')

    item = get_object_or_404(Inventario, id_inventario=id_inventario)
    if request.method == 'POST':
        item.delete()
        messages.success(request, f'✓ Artículo de inventario {id_inventario} eliminado correctamente')
        return redirect('listar_inventario')
    return render(request, 'inventario/confirmar_eliminar.html', {'item': item})


def eliminar_mantenimiento(request, id_mantenimiento):
    """Eliminar un mantenimiento"""
    if 'usuario_id' not in request.session:
        return redirect('login')
    
    mantenimiento = get_object_or_404(Mantenimiento, id_mantenimiento=id_mantenimiento)
    
    if request.method == 'POST':
        try:
            id_temp = mantenimiento.id_mantenimiento
            mantenimiento.delete()
            messages.success(request, f"✓ Mantenimiento {id_temp} eliminado correctamente")
            return redirect('listar_mantenimientos')
        except Exception as e:
            messages.error(request, f"✗ Error al eliminar: {e}")
            return redirect('ver_mantenimiento', id_mantenimiento=id_mantenimiento)
    
    data = {
        'mantenimiento': mantenimiento,
    }
    
    return render(request, 'mantenimiento/confirmar_eliminar.html', data)

def dashboard_mantenimiento(request):
    if 'usuario_id' not in request.session:
        return redirect('login')

    # 1. KPIs (Indicadores clave)
    total_mtto = Mantenimiento.objects.count()
    costo_total = Mantenimiento.objects.aggregate(total=Sum('costo'))['total'] or 0
    
    # 2. Datos para Gráfica de Barras (Estados)
    conteo_estado = Mantenimiento.objects.values('estado').annotate(total=Count('id_mantenimiento'))
    data_estado = [{'label': Mantenimiento(estado=i['estado']).get_estado_display().upper(), 'total': i['total']} for i in conteo_estado]
    
    # 3. Datos para Gráfica de Dona (Tipos de Mantenimiento)
    conteo_tipo = Mantenimiento.objects.values('tipo_mantenimiento').annotate(total=Count('id_mantenimiento'))
    data_tipo = [{'label': Mantenimiento(tipo_mantenimiento=i['tipo_mantenimiento']).get_tipo_mantenimiento_display().upper(), 'total': i['total']} for i in conteo_tipo]

    context = {
        'total_mantenimientos': total_mtto,
        'costo_total': costo_total,
        'labels_estado': json.dumps([i['label'] for i in data_estado]),
        'valores_estado': json.dumps([i['total'] for i in data_estado]),
        'labels_tipo': json.dumps([i['label'] for i in data_tipo]),
        'valores_tipo': json.dumps([i['total'] for i in data_tipo]),
    }

    return render(request, 'mantenimiento/estadistica.html', context)