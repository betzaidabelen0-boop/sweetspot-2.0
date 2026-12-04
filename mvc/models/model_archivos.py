"""RTT04: guardado y borrado de fotografías en static/fotos/."""
import logging
import os
import re
import time
from typing import Any

logger = logging.getLogger(__name__)

CARPETA_FOTOS = os.path.join("static", "fotos")
EXTENSIONES = (".jpg", ".jpeg", ".png", ".webp")
MAXIMO_BYTES = 5 * 1024 * 1024


class ErrorArchivo(ValueError):
    """La imagen no es válida (extensión o tamaño)."""


def contenido_de(campo: Any) -> bytes:
    """Bytes del archivo subido (web.py usa la librería multipart: los bytes viven en .raw)."""
    crudo = getattr(campo, "raw", None)
    if isinstance(crudo, bytes):
        return crudo
    valor = getattr(campo, "value", b"")
    return valor if isinstance(valor, bytes) else b""


def hay_archivo(campo: Any) -> bool:
    return bool(getattr(campo, "filename", "")) and len(contenido_de(campo)) > 0


def guardar_foto(campo: Any) -> str:
    """Valida la extensión, evita colisiones con un timestamp y regresa la ruta pública."""
    try:
        nombre_original = os.path.basename(str(campo.filename).replace("\\", "/"))
        _, extension = os.path.splitext(nombre_original.lower())
        if extension not in EXTENSIONES:
            raise ErrorArchivo("La foto debe ser .jpg, .jpeg, .png o .webp")
        contenido = contenido_de(campo)
        if len(contenido) > MAXIMO_BYTES:
            raise ErrorArchivo("La foto no debe pesar más de 5 MB")
        base = re.sub(r"[^a-z0-9_-]+", "-", os.path.splitext(nombre_original.lower())[0]).strip("-") or "foto"
        nombre = f"{int(time.time() * 1000)}_{base[:40]}{extension}"
        os.makedirs(CARPETA_FOTOS, exist_ok=True)
        with open(os.path.join(CARPETA_FOTOS, nombre), "wb") as archivo:
            archivo.write(contenido)
        return f"/static/fotos/{nombre}"
    except ErrorArchivo:
        raise
    except OSError as error:
        logger.error("ERROR 301: %s", error)
        raise ErrorArchivo("No se pudo guardar la foto") from error


def borrar_foto(ruta: str | None) -> None:
    """Borra la foto solo si vive en static/fotos/ (las imágenes por defecto se conservan)."""
    try:
        if not ruta or not ruta.startswith("/static/fotos/"):
            return
        fisica = os.path.join(CARPETA_FOTOS, os.path.basename(ruta))
        if os.path.exists(fisica):
            os.remove(fisica)
    except OSError as error:
        logger.error("ERROR 302: %s", error)
