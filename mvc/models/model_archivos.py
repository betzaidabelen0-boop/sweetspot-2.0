"""RTT04: guardado y borrado de fotografías en Supabase Storage (bucket público «fotos»).

Antes se guardaban en static/fotos/, pero Render borra ese disco en cada despliegue y las
fotos desaparecían. En Storage quedan permanentes y la columna «fotografia» guarda su URL pública.
"""
import logging
import os
import re
import time
from typing import Any

from mvc.models.model_base import obtener_cliente

logger = logging.getLogger(__name__)

BUCKET = "fotos"
MARCA_STORAGE = f"/storage/v1/object/public/{BUCKET}/"
TIPOS = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
CARPETA_FOTOS = os.path.join("static", "fotos")  # fotos antiguas guardadas en disco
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
        almacen = _bucket()
        almacen.upload(nombre, contenido, {"content-type": TIPOS[extension], "upsert": "false"})
        return almacen.get_public_url(nombre).rstrip("?")
    except ErrorArchivo:
        raise
    except Exception as error:
        logger.error("ERROR 301: %s", error)
        raise ErrorArchivo("No se pudo guardar la foto, intente de nuevo") from error


_bucket_listo = False


def _bucket() -> Any:
    """Regresa el bucket «fotos»; la primera vez lo crea como público si aún no existe."""
    global _bucket_listo
    storage = obtener_cliente().storage
    if not _bucket_listo:
        try:
            storage.get_bucket(BUCKET)
        except Exception:
            storage.create_bucket(BUCKET, options={"public": True, "allowed_mime_types": list(set(TIPOS.values())),
                                                   "file_size_limit": MAXIMO_BYTES})
            logger.info("Bucket «%s» creado en Supabase Storage", BUCKET)
        _bucket_listo = True
    return storage.from_(BUCKET)


def borrar_foto(ruta: str | None) -> None:
    """Borra la foto de Storage (o de static/fotos/ si es antigua); las imágenes por defecto se conservan."""
    try:
        if not ruta:
            return
        if MARCA_STORAGE in ruta:
            nombre = ruta.split(MARCA_STORAGE, 1)[1].split("?", 1)[0]
            _bucket().remove([nombre])
        elif ruta.startswith("/static/fotos/"):
            fisica = os.path.join(CARPETA_FOTOS, os.path.basename(ruta))
            if os.path.exists(fisica):
                os.remove(fisica)
    except Exception as error:
        logger.error("ERROR 302: %s", error)
