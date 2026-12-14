"""SweetsPot: punto de entrada de la aplicación (web.py, patrón MVC)."""
import logging
import os

import web

# Público (lo que ve el cliente)
from mvc.controllers.publico.index import Index
from mvc.controllers.publico.productos import Productos
from mvc.controllers.publico.producto import Producto
from mvc.controllers.publico.paquetes import Paquetes
from mvc.controllers.publico.detalle_paquete import DetallePaquete
from mvc.controllers.publico.carrito import Carrito, CarritoAgregar, CarritoPaquete
from mvc.controllers.publico.complementos import Complementos
from mvc.controllers.publico.agendamiento import Agendamiento, ReservacionConfirmada
from mvc.controllers.publico.no_encontrado import pagina_no_encontrada

# Cuentas de clientes (obligatorias para ver el catálogo y reservar)
from mvc.controllers.clientes.cuenta import (Entrar, OlvidePassword, ReenviarVerificacion, Registro, Restablecer,
                                             Salir, Verificar)
from mvc.controllers.clientes.reservaciones import CancelarReservacion, MisReservaciones

# Módulo 1: autenticación y sesiones
from mvc.controllers.admin.login import Login
from mvc.controllers.admin.cerrar_sesion import CerrarSesion
from mvc.controllers.admin.index import AdminIndex
from mvc.controllers.admin.recuperar_password import RecuperarPassword
from mvc.controllers.admin.cambiar_password import CambiarPassword

# Módulos del administrador (controladores de acción única)
from mvc.controllers.admin.usuarios.lista_usuarios import ListaUsuarios
from mvc.controllers.admin.usuarios.ver_usuario import VerUsuario
from mvc.controllers.admin.usuarios.insertar_usuario import InsertarUsuario
from mvc.controllers.admin.usuarios.actualizar_usuario import ActualizarUsuario
from mvc.controllers.admin.usuarios.borrar_usuario import BorrarUsuario
from mvc.controllers.admin.productos.lista_productos import ListaProductos
from mvc.controllers.admin.productos.ver_producto import VerProducto
from mvc.controllers.admin.productos.insertar_producto import InsertarProducto
from mvc.controllers.admin.productos.actualizar_producto import ActualizarProducto
from mvc.controllers.admin.productos.borrar_producto import BorrarProducto
from mvc.controllers.admin.paquetes.lista_paquetes import ListaPaquetes
from mvc.controllers.admin.paquetes.ver_paquete import VerPaquete
from mvc.controllers.admin.paquetes.insertar_paquete import InsertarPaquete
from mvc.controllers.admin.paquetes.actualizar_paquete import ActualizarPaquete
from mvc.controllers.admin.paquetes.borrar_paquete import BorrarPaquete
from mvc.controllers.admin.horarios.lista_horarios import ListaHorarios
from mvc.controllers.admin.horarios.ver_horario import VerHorario
from mvc.controllers.admin.horarios.insertar_horario import InsertarHorario
from mvc.controllers.admin.horarios.actualizar_horario import ActualizarHorario
from mvc.controllers.admin.horarios.borrar_horario import BorrarHorario
from mvc.controllers.admin.reservaciones.lista_reservaciones import ListaReservaciones
from mvc.controllers.admin.reservaciones.ver_reservacion import VerReservacion
from mvc.controllers.admin.reservaciones.insertar_reservacion import InsertarReservacion
from mvc.controllers.admin.reservaciones.borrar_reservacion import BorrarReservacion
from mvc.controllers.admin.reservaciones.estado_reservacion import EstadoReservacion
from mvc.controllers.admin.perfil.perfil import Perfil
from mvc.controllers.admin.agenda.agenda import Agenda
from mvc.controllers.admin.clientes.lista_clientes import ListaClientes

# Los errores van a app.log y también a la consola: en Render, la consola es la pestaña «Logs»
# (el archivo app.log no se puede ver ahí).
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.FileHandler("app.log", encoding="utf-8"), logging.StreamHandler()],
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

web.config.debug = False

urls = (
    # Público
    '/', 'Index',
    '/productos', 'Productos',
    '/producto', 'Producto',
    '/paquetes', 'Paquetes',
    '/detalle_paquete', 'DetallePaquete',
    '/carrito', 'Carrito',
    '/carrito/agregar', 'CarritoAgregar',
    '/carrito/paquete', 'CarritoPaquete',
    '/complementos', 'Complementos',
    '/agendamiento', 'Agendamiento',
    '/reservacion', 'ReservacionConfirmada',

    # Cuentas de clientes
    '/registro', 'Registro',
    '/verificar', 'Verificar',
    '/reenviar_verificacion', 'ReenviarVerificacion',
    '/entrar', 'Entrar',
    '/olvide_password', 'OlvidePassword',
    '/restablecer', 'Restablecer',
    '/salir', 'Salir',
    '/mis_reservaciones', 'MisReservaciones',
    '/cancelar_reservacion', 'CancelarReservacion',

    # Módulo 1: autenticación
    '/login', 'Login',
    '/cerrar_sesion', 'CerrarSesion',
    '/recuperar_password', 'RecuperarPassword',

    # Panel (todas validan la sesión contra sesiones_abiertas)
    '/admin/?', 'AdminIndex',
    '/admin/cambiar_password', 'CambiarPassword',
    '/admin/perfil', 'Perfil',
    '/admin/agenda', 'Agenda',
    '/admin/clientes', 'ListaClientes',
    '/admin/usuarios/?', 'ListaUsuarios',
    '/admin/usuarios/ver', 'VerUsuario',
    '/admin/usuarios/insertar', 'InsertarUsuario',
    '/admin/usuarios/actualizar', 'ActualizarUsuario',
    '/admin/usuarios/borrar', 'BorrarUsuario',
    '/admin/productos/?', 'ListaProductos',
    '/admin/productos/ver', 'VerProducto',
    '/admin/productos/insertar', 'InsertarProducto',
    '/admin/productos/actualizar', 'ActualizarProducto',
    '/admin/productos/borrar', 'BorrarProducto',
    '/admin/paquetes/?', 'ListaPaquetes',
    '/admin/paquetes/ver', 'VerPaquete',
    '/admin/paquetes/insertar', 'InsertarPaquete',
    '/admin/paquetes/actualizar', 'ActualizarPaquete',
    '/admin/paquetes/borrar', 'BorrarPaquete',
    '/admin/horarios/?', 'ListaHorarios',
    '/admin/horarios/ver', 'VerHorario',
    '/admin/horarios/insertar', 'InsertarHorario',
    '/admin/horarios/actualizar', 'ActualizarHorario',
    '/admin/horarios/borrar', 'BorrarHorario',
    '/admin/reservaciones/?', 'ListaReservaciones',
    '/admin/reservaciones/ver', 'VerReservacion',
    '/admin/reservaciones/insertar', 'InsertarReservacion',
    '/admin/reservaciones/borrar', 'BorrarReservacion',
    '/admin/reservaciones/estado', 'EstadoReservacion',
)

app = web.application(urls, globals())
app.notfound = pagina_no_encontrada

# RTT05: sesiones de web.py (cookie httponly) validadas en cada petición contra Supabase
web.config.session_parameters.update({
    "cookie_name": "sweetspot_sesion",
    "cookie_path": "/",
    "httponly": True,
    "samesite": "Lax",
    "secure": os.environ.get("COOKIE_SEGURA", "") == "1",
    "timeout": 8 * 60 * 60,
    # True: si la cookie apunta a una sesión que ya no existe (p. ej. tras reiniciar el servidor),
    # web.py crea una nueva en vez de fallar con KeyError 'ip'. La vigencia real la controla
    # sesiones_abiertas (8 h) en cada petición del panel.
    "ignore_expiry": True,
    "secret_key": os.environ.get("SECRET_KEY", "SweetsPot-clave-secreta-2026"),
})
if web.config.get("_session") is None:
    web.config._session = web.session.Session(app, web.session.DiskStore("sesiones"),
                                              initializer={"token": None, "email": None, "rol": None,
                                                           "usuario_id": None, "csrf": None,
                                                           "debe_cambiar": False, "nombre": "", "foto": "",
                                                           "cliente_id": None, "cliente_nombre": "", "cliente_email": "",
                                                           "cliente_telefono": "", "cliente_sello": ""})


def cabeceras_seguridad(manejador):
    """Cabeceras básicas: evita que el sitio se cargue en iframes y que se adivine el tipo de archivo."""
    # Redirecciones relativas ("/admin" en vez de "http://localhost:8080/admin"): así funcionan
    # detrás de proxies como GitHub Codespaces o un servidor en producción.
    web.ctx.home = web.ctx.homepath
    resultado = manejador()
    web.header("X-Frame-Options", "DENY")
    web.header("X-Content-Type-Options", "nosniff")
    web.header("Referrer-Policy", "same-origin")
    if web.ctx.path.startswith("/admin") or web.ctx.path in ("/login", "/recuperar_password", "/entrar", "/registro",
                                                             "/olvide_password", "/restablecer", "/verificar"):
        web.header("Cache-Control", "no-store")
    return resultado


app.add_processor(cabeceras_seguridad)

if __name__ == "__main__":
    app.run()
