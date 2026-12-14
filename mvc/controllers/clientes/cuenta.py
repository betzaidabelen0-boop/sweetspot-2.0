"""Cuentas de clientes: registro, verificación del correo, inicio de sesión, recuperación y salida.

Rutas: /registro  /verificar  /reenviar_verificacion  /entrar  /olvide_password  /restablecer  /salir
"""
import html
import logging
from typing import Any

import web

from mvc.controllers.clientes import sesion as sesion_cliente
from mvc.controllers.clientes.validar import error_correo, error_nombre, normalizar_telefono
from mvc.controllers.publico.vista import render
from mvc.controllers.validar_password import errores_password
from mvc.models.model_clientes import ModelClientes
from mvc.models.model_correo import correo_configurado, enviar_correo

logger = logging.getLogger(__name__)

SIN_CORREO = ("Por ahora no es posible crear cuentas porque el envío de correos no está disponible "
              "(lo necesitamos para confirmar su correo). Intente más tarde.")
MENSAJE_REENVIO = ("Si la cuenta existe y aún no está verificada, le enviamos un enlace nuevo. "
                   "Revise también la carpeta de spam (puede pedir otro cada 2 minutos).")
MENSAJE_RECUPERAR = ("Si el correo tiene una cuenta, en unos minutos le llegará un enlace para crear una contraseña nueva. "
                     "Vence en 30 minutos. Revise también la carpeta de spam.")


def _texto(entrada: Any, campo: str) -> str:
    return str(getattr(entrada, campo, "") or "").strip()


def _correo(titulo: str, nombre: str, parrafo: str, enlace: str, boton: str, pie: str) -> str:
    return f"""
    <div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;color:#2f2928">
      <h2 style="color:#73324f">SweetsPot · {html.escape(titulo)}</h2>
      <p>Hola {html.escape(nombre)}:</p>
      <p>{html.escape(parrafo)}</p>
      <p style="text-align:center;margin:28px 0">
        <a href="{html.escape(enlace)}" style="background:#73324f;color:#fff;padding:12px 22px;border-radius:8px;text-decoration:none">{html.escape(boton)}</a></p>
      <p style="font-size:12px;color:#786f6b">Si el botón no funciona, copie este enlace en su navegador:<br>{html.escape(enlace)}</p>
      <p style="color:#786f6b;font-size:12px">{html.escape(pie)}</p>
    </div>"""


def enviar_verificacion(email: str, nombre: str, token: str) -> bool:
    enlace = sesion_cliente.url_absoluta(f"/verificar?token={token}")
    return enviar_correo(email, "Confirma tu correo en SweetsPot", _correo(
        "Confirma tu correo", nombre, "Gracias por registrarte. Confirma que este correo es tuyo para ver el catálogo "
        "y reservar tu mesa de dulces. El enlace vence en 24 horas.", enlace, "Confirmar mi correo",
        "Si no creaste esta cuenta, ignora este mensaje."))


def mensaje(titulo: str, texto: str, enlace: str = "", texto_enlace: str = "", tipo: str = "exito") -> Any:
    return render.clientes.mensaje({"titulo": titulo, "texto": texto, "enlace": enlace,  # type: ignore[attr-defined]
                                    "texto_enlace": texto_enlace, "tipo": tipo})


class Registro:

    def GET(self) -> Any:
        if sesion_cliente.cliente_actual():
            raise web.seeother("/productos")
        aviso = sesion_cliente.texto_motivo(web.input(motivo="").motivo)
        return render.clientes.registro({"aviso": aviso}, [])  # type: ignore[attr-defined]

    def POST(self) -> Any:
        entrada = web.input(nombre="", email="", telefono="", password="", confirmar="")
        datos = {"nombre": " ".join(_texto(entrada, "nombre").split()), "email": _texto(entrada, "email").lower(),
                 "telefono": _texto(entrada, "telefono")}
        errores = [e for e in (error_nombre(datos["nombre"]), error_correo(datos["email"])) if e]
        telefono = normalizar_telefono(datos["telefono"])
        if telefono is None:
            errores.append("El teléfono debe tener exactamente 10 dígitos, sin lada (ej. 7751234567).")
        errores.extend(errores_password(entrada.password, datos["email"]))
        if entrada.password != entrada.confirmar:
            errores.append("Las contraseñas no coinciden.")
        if not correo_configurado():
            errores.insert(0, SIN_CORREO)
        if not errores and ModelClientes().correo_existe(datos["email"]):
            errores.append("Ese correo ya tiene una cuenta. Inicie sesión o use «¿Olvidó su contraseña?».")
        if errores:
            return render.clientes.registro(datos, errores)  # type: ignore[attr-defined]
        token = ModelClientes().registrar(datos["nombre"], datos["email"], telefono or "", entrada.password)
        if token is None:
            logger.error("ERROR 3201: no se registró la cuenta de %s", datos["email"])
            return render.clientes.registro(datos, ["No pudimos crear la cuenta, intente de nuevo."])  # type: ignore[attr-defined]
        if not enviar_verificacion(datos["email"], datos["nombre"], token):
            logger.error("ERROR 3202: no salió el correo de verificación de %s", datos["email"])
        logger.info("Cuenta de cliente creada: %s", datos["email"])
        return mensaje("Revise su correo",
                       f"Le enviamos un enlace a {datos['email']} para confirmar que el correo es suyo. "
                       "Cuando lo abra podrá iniciar sesión. Si no llega en unos minutos, revise la carpeta de spam.",
                       "/entrar", "Ir a iniciar sesión")


class Verificar:

    def GET(self) -> Any:
        cliente = ModelClientes().verificar(web.input(token="").token)
        if cliente is None:
            return mensaje("Enlace no válido", "El enlace ya se usó o venció. Inicie sesión para pedir uno nuevo.",
                           "/entrar", "Ir a iniciar sesión", "error")
        # El enlace solo confirma el correo; para entrar se pide la contraseña
        return mensaje("¡Correo confirmado!", f"Gracias, {cliente['nombre']}. Inicie sesión para ver el catálogo y reservar su mesa.",
                       "/entrar", "Iniciar sesión")


class ReenviarVerificacion:

    def POST(self) -> Any:
        email = _texto(web.input(email=""), "email").lower()
        if email and correo_configurado():
            nuevo = ModelClientes().nuevo_token_verificacion(email)
            if nuevo:
                enviar_verificacion(email, nuevo[1], nuevo[0])
        return mensaje("Revise su correo", MENSAJE_REENVIO, "/entrar", "Ir a iniciar sesión")


class Entrar:

    def GET(self) -> Any:
        entrada = web.input(siguiente="", motivo="")
        siguiente = sesion_cliente.destino_seguro(entrada.siguiente)
        if sesion_cliente.cliente_actual():
            raise web.seeother(siguiente)
        return render.clientes.entrar({"email": "", "error": "", "pendiente": False, "siguiente": siguiente,  # type: ignore[attr-defined]
                                       "motivo": entrada.motivo if sesion_cliente.texto_motivo(entrada.motivo) else "",
                                       "aviso": sesion_cliente.texto_motivo(entrada.motivo)})

    def POST(self) -> Any:
        entrada = web.input(email="", password="", siguiente="")
        email = _texto(entrada, "email").lower()
        siguiente = sesion_cliente.destino_seguro(entrada.siguiente)
        cliente = ModelClientes().autenticar(email, entrada.password) if email and entrada.password else None
        if cliente is None:
            return render.clientes.entrar({"email": email, "pendiente": False, "siguiente": siguiente,  # type: ignore[attr-defined]
                                           "motivo": "", "aviso": "",
                                           "error": "Correo o contraseña incorrectos. Revise que el correo sea el "
                                                    "mismo con el que se registró, o use «¿Olvidó su contraseña?»."})
        if not cliente["verificado"]:
            return render.clientes.entrar({"email": email, "pendiente": True, "siguiente": siguiente,  # type: ignore[attr-defined]
                                           "motivo": "", "aviso": "",
                                           "error": "Todavía no puede entrar porque no ha confirmado su correo. "
                                                    "Abra el enlace que le enviamos (revise también spam) o pida uno nuevo."})
        sesion_cliente.iniciar(cliente)
        logger.info("Inicio de sesión de cliente: %s", cliente["email"])
        raise web.seeother(siguiente)


class OlvidePassword:

    def GET(self) -> Any:
        return render.clientes.olvide({"email": "", "error": "", "aviso": ""})  # type: ignore[attr-defined]

    def POST(self) -> Any:
        email = _texto(web.input(email=""), "email").lower()
        if error_correo(email):
            return render.clientes.olvide({"email": email, "error": "Escriba un correo válido.", "aviso": ""})  # type: ignore[attr-defined]
        if not correo_configurado():
            return render.clientes.olvide({"email": email, "aviso": "",  # type: ignore[attr-defined]
                                           "error": "Por ahora no podemos enviar correos. Intente más tarde."})
        nuevo = ModelClientes().token_recuperacion(email)
        if nuevo:
            token, nombre = nuevo
            enlace = sesion_cliente.url_absoluta(f"/restablecer?token={token}")
            enviar_correo(email, "Crea una contraseña nueva en SweetsPot", _correo(
                "Recuperar contraseña", nombre, "Recibimos una solicitud para cambiar tu contraseña. "
                "El enlace vence en 30 minutos y solo se puede usar una vez.", enlace, "Crear contraseña nueva",
                "Si no lo pediste, ignora este correo: tu contraseña actual sigue funcionando."))
        # Mismo mensaje exista o no la cuenta: así nadie averigua qué correos están registrados
        return render.clientes.olvide({"email": "", "error": "", "aviso": MENSAJE_RECUPERAR})  # type: ignore[attr-defined]


class Restablecer:

    def GET(self) -> Any:
        token = web.input(token="").token
        if ModelClientes().por_token_recuperacion(token) is None:
            return mensaje("Enlace no válido", "El enlace ya se usó o venció. Pida uno nuevo.",
                           "/olvide_password", "Pedir otro enlace", "error")
        return render.clientes.restablecer(token, [])  # type: ignore[attr-defined]

    def POST(self) -> Any:
        entrada = web.input(token="", password="", confirmar="")
        cliente = ModelClientes().por_token_recuperacion(entrada.token)
        if cliente is None:
            return mensaje("Enlace no válido", "El enlace ya se usó o venció. Pida uno nuevo.",
                           "/olvide_password", "Pedir otro enlace", "error")
        errores = errores_password(entrada.password, cliente["email"])
        if entrada.password != entrada.confirmar:
            errores.append("Las contraseñas no coinciden.")
        if errores:
            return render.clientes.restablecer(entrada.token, errores)  # type: ignore[attr-defined]
        actualizado = ModelClientes().restablecer(entrada.token, entrada.password)
        if actualizado is None:
            logger.error("ERROR 3203: no se cambió la contraseña de %s", cliente["email"])
            return render.clientes.restablecer(entrada.token, ["No se pudo guardar, intente de nuevo."])  # type: ignore[attr-defined]
        # Las sesiones abiertas con la contraseña anterior dejan de servir (cambia el «sello»)
        sesion_cliente.iniciar(actualizado)
        return mensaje("Contraseña actualizada", "Listo. Ya puede seguir con su pedido.", "/productos", "Ver el catálogo")


class Salir:

    def GET(self) -> Any:
        sesion_cliente.cerrar()
        raise web.seeother("/")
