"""Sesión de los clientes (cuentas de public.clientes).

Vive en la misma sesión de web.py que el panel, pero con sus propias llaves (cliente_*): entrar o salir
como cliente no toca la sesión del personal. requiere_cliente() protege el catálogo y el pedido.
"""
import logging
import os
from typing import Any
from urllib.parse import urlencode

import web

from mvc.models.model_clientes import ModelClientes

logger = logging.getLogger(__name__)

LLAVES = ("cliente_id", "cliente_nombre", "cliente_email", "cliente_telefono", "cliente_sello")


def _sesion() -> Any:
    return web.config._session


def cliente_actual() -> dict[str, Any] | None:
    """Datos del cliente con sesión (sin consultar la base): para el menú y para llenar formularios."""
    s = _sesion()
    if not s.get("cliente_id"):
        return None
    return {"id": s.get("cliente_id"), "nombre": s.get("cliente_nombre") or "",
            "email": s.get("cliente_email") or "", "telefono": s.get("cliente_telefono") or ""}


def iniciar(cliente: dict[str, Any]) -> None:
    s = _sesion()
    s.cliente_id = cliente["id"]
    s.cliente_nombre = cliente["nombre"]
    s.cliente_email = cliente["email"]
    s.cliente_telefono = cliente["telefono"]
    s.cliente_sello = cliente["sello"]


def cerrar() -> None:
    s = _sesion()
    for llave in LLAVES:
        setattr(s, llave, None)


def destino_seguro(valor: str, respaldo: str = "/productos") -> str:
    """Solo rutas internas («/productos?…»): evita que un enlace mande al cliente a otro sitio."""
    valor = str(valor or "")
    if valor.startswith("/") and not valor.startswith("//") and "\\" not in valor:
        return valor
    return respaldo


# Por qué se pidió iniciar sesión. En la URL solo viaja la clave; el texto sale de aquí,
# así nadie puede poner su propio mensaje en la pantalla con un enlace.
MOTIVOS = {
    "catalogo": "No puede ver el catálogo ni los precios porque no ha iniciado sesión.",
    "paquetes": "No puede ver los paquetes ni sus precios porque no ha iniciado sesión.",
    "carrito": "No puede usar el carrito porque no ha iniciado sesión.",
    "personalizar": "No puede personalizar su mesa porque no ha iniciado sesión.",
    "agendar": "No puede reservar una fecha porque no ha iniciado sesión.",
    "reservacion": "No puede ver esta reservación porque no ha iniciado sesión con la cuenta que la hizo.",
    "sesion": "Su sesión terminó (por ejemplo, porque la contraseña se cambió en otro dispositivo). Vuelva a entrar.",
}
RUTAS = (
    ("/productos", "catalogo"), ("/producto", "catalogo"), ("/paquetes", "paquetes"),
    ("/detalle_paquete", "paquetes"), ("/carrito", "carrito"), ("/complementos", "personalizar"),
    ("/agendamiento", "agendar"), ("/reservacion", "reservacion"),
)


def motivo_de(ruta: str) -> str:
    for inicio, clave in RUTAS:
        if ruta == inicio or ruta.startswith(inicio + "/"):
            return clave
    return ""


def texto_motivo(clave: str) -> str:
    return MOTIVOS.get(str(clave or ""), "")


def requiere_cliente() -> dict[str, Any]:
    """Catálogo, carrito y agendamiento solo con cuenta verificada. Si la contraseña cambió
    (otro dispositivo usó «Olvidé mi contraseña»), la sesión vieja deja de servir."""
    s = _sesion()
    if s.get("cliente_id"):
        cliente = ModelClientes().buscar(int(s.get("cliente_id")))
        if cliente and cliente["verificado"] and cliente["sello"] == s.get("cliente_sello"):
            s.cliente_nombre, s.cliente_telefono = cliente["nombre"], cliente["telefono"]
            return cliente
        cerrar()
        motivo = "sesion"
    else:
        motivo = motivo_de(web.ctx.path)
    siguiente = web.ctx.fullpath if web.ctx.method == "GET" else "/productos"
    raise web.seeother("/entrar?" + urlencode({"siguiente": destino_seguro(siguiente), "motivo": motivo}))


def url_absoluta(ruta: str) -> str:
    """Enlace completo para los correos. SITIO_URL (p. ej. https://sweetspot.onrender.com) manda;
    si no existe se arma con el dominio de la petición (respetando el https del proxy)."""
    base = os.environ.get("SITIO_URL", "").rstrip("/")
    if not base:
        protocolo = web.ctx.env.get("HTTP_X_FORWARDED_PROTO", "").split(",")[0].strip() or web.ctx.protocol
        base = f"{protocolo}://{web.ctx.host}{web.ctx.homepath}"
    return base + ruta
