"""Conexión a Supabase y funciones de seguridad compartidas por todos los modelos.

- RTT02: el cliente se crea con SUPABASE_URL y SUPABASE_KEY leídas del archivo .env.
- RNT02 / RTT05: los id viajan en las URL firmados como "id:HMAC-SHA256".
"""
import hashlib
import hmac
import logging
import os
import secrets

from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()

logger = logging.getLogger(__name__)

# Clave con la que se firman los id. Se toma del .env; si no existe se usa la de respaldo.
CLAVE_SECRETA: bytes = os.environ.get("SECRET_KEY", "SweetsPot-clave-secreta-2026").encode("utf-8")

_cliente: Client | None = None


def obtener_cliente() -> Client:
    """Regresa un único cliente de Supabase para toda la aplicación."""
    global _cliente
    if _cliente is None:
        url = os.environ.get("SUPABASE_URL", "")
        llave = os.environ.get("SUPABASE_KEY", "") or os.environ.get("SUPABASE_PUBLISHABLE_KEY", "")
        _cliente = create_client(url, llave)
    return _cliente


def generar_hash(id_registro: int) -> str:
    """Firma un id: regresa "id:firma"."""
    try:
        firma = hmac.new(CLAVE_SECRETA, str(int(id_registro)).encode("utf-8"), hashlib.sha256).hexdigest()
        return f"{int(id_registro)}:{firma}"
    except (TypeError, ValueError) as error:
        logger.error("ERROR 106: %s", error)
        return ""


def validar_hash(hash_a_validar: str | None) -> int | None:
    """Regresa el id si la firma es válida; si fue alterada regresa None."""
    try:
        if not hash_a_validar:
            return None
        id_str, separador, _ = hash_a_validar.partition(":")
        if separador and id_str.isdigit():
            esperado = generar_hash(int(id_str))
            if hmac.compare_digest(esperado, hash_a_validar):
                return int(id_str)
        return None
    except (TypeError, ValueError) as error:
        logger.error("ERROR 107: %s", error)
        return None


def hash_password(password: str) -> str:
    """Contraseña protegida con PBKDF2-SHA256 y sal aleatoria: pbkdf2_sha256$iteraciones$sal$hash."""
    iteraciones = 260000
    sal = secrets.token_hex(16)
    calculado = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), sal.encode("utf-8"), iteraciones).hex()
    return f"pbkdf2_sha256${iteraciones}${sal}${calculado}"


def verificar_password(password: str, guardado: str | None) -> bool:
    """Compara una contraseña con el hash guardado sin revelar diferencias por tiempo."""
    try:
        if not guardado:
            return False
        algoritmo, iteraciones, sal, esperado = guardado.split("$")
        if algoritmo != "pbkdf2_sha256":
            return False
        calculado = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), sal.encode("utf-8"), int(iteraciones)).hex()
        return hmac.compare_digest(calculado, esperado)
    except ValueError as error:
        logger.error("ERROR 108: %s", error)
        return False


class ModelBase:
    """Clase padre de los modelos: comparte el cliente de Supabase y el hash de los id."""

    tabla: str = ""

    def __init__(self) -> None:
        try:
            self.supabase: Client = obtener_cliente()
        except Exception as error:
            logger.error("ERROR 100: %s", error)
            raise

    @staticmethod
    def generar_hash(id_registro: int) -> str:
        return generar_hash(id_registro)

    @staticmethod
    def validar_hash(hash_a_validar: str | None) -> int | None:
        return validar_hash(hash_a_validar)

    # Nombres anteriores (camelCase) que usaban los controladores del catálogo
    generarHash = generar_hash
    validarHash = validar_hash

    def firmar(self, registro: dict, *campos: str) -> dict:
        """Reemplaza en el registro los id numéricos por su versión firmada."""
        for campo in ("id", *campos):
            if registro.get(campo) is not None:
                registro[campo] = generar_hash(int(registro[campo]))
        return registro
