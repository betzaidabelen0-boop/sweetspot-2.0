"""Utilidades del módulo de reservaciones (RF-17 a RF-20)."""
import re
from typing import Any

from mvc.controllers.admin.base import dinero, fecha_corta, mensaje, render
from mvc.controllers.validar_reservacion import ESTILOS, TIPOS_ESPACIO, TIPOS_EVENTO
from mvc.models.model_paquetes import ModelPaquetes
from mvc.models.model_productos import ModelProductos
from mvc.models.model_reservaciones import ESTADOS

LIBERAN = ("cancelada", "rechazada")
CAMBIOS = ("pendiente", "confirmada", "rechazada", "cancelada", "completada")

# Renglones que el sitio guarda en «comentarios» al agendar (ver carrito.resumen_texto)
LINEAS = (
    ("paquete", re.compile(r"^Paquete (?P<nombre>.+): \$(?P<importe>[\d,.]+)$")),
    ("producto", re.compile(r"^(?P<nombre>.+) x (?P<cantidad>\d+) piezas: \$(?P<importe>[\d,.]+)$")),
    # Con paquete, el letrero y los globos llevan un ajuste que puede ser descuento: «: −$300»
    ("complemento", re.compile(r"^Complemento (?P<nombre>.+): (?P<signo>−?)\$(?P<importe>[\d,.]+)$")),
    ("montaje", re.compile(r"^(?P<nombre>Montaje esencial): \$(?P<importe>[\d,.]+)$")),
)


def no_encontrada() -> Any:
    return mensaje("Reservación no encontrada", "El enlace no es válido o la reservación ya no existe.",
                   "/admin/reservaciones", "Regresar a reservaciones", "error", "reservaciones")


def adornar(r: dict[str, Any]) -> dict[str, Any]:
    r["fecha_texto"] = fecha_corta(r.get("fecha_evento"))
    r["total_texto"] = dinero(r.get("total_estimado"))
    return r


def formulario(reservacion: dict[str, Any], errores: list[str], nuevo: bool) -> Any:
    opciones = {"tipos": TIPOS_EVENTO, "estilos": ESTILOS, "espacios": TIPOS_ESPACIO, "estados": ESTADOS,
                "paquetes": ModelPaquetes().listar()}
    return render.reservaciones.form_reservacion(reservacion, opciones, errores, nuevo)


def pedido(r: dict[str, Any], con_fotos: bool = True) -> tuple[list[dict[str, Any]], str]:
    """Separa el pedido (con la foto de cada producto o paquete) de los comentarios libres del cliente."""
    renglones: list[dict[str, Any]] = []
    libres: list[str] = []
    for linea in str(r.get("comentarios") or "").splitlines():
        for tipo, patron in LINEAS:
            encontrado = patron.match(linea.strip())
            if encontrado:
                renglones.append({"tipo": tipo, **encontrado.groupdict(), "imagen": ""})
                break
        else:
            libres.append(linea)
    if renglones and con_fotos:
        fotos = {p["nombre"].strip().lower(): p.get("fotografia") for p in ModelProductos().listarTodos()}
        fotos_paquetes = {p["nombre"].strip().lower(): p.get("fotografia") for p in ModelPaquetes().listar()}
        for renglon in renglones:
            origen = fotos_paquetes if renglon["tipo"] == "paquete" else fotos
            renglon["imagen"] = origen.get(renglon["nombre"].strip().lower()) or ""
    return renglones, "\n".join(libres).strip()
