"""Modelo de la tabla clientes: registro, verificación del correo y recuperación de contraseña.

Los enlaces que se mandan por correo llevan un token aleatorio; en la base solo se guarda su SHA-256,
así que una copia de la tabla no sirve para verificar cuentas ni para cambiar contraseñas.
"""
import hashlib
import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from mvc.models.model_base import ModelBase, hash_password, verificar_password

logger = logging.getLogger(__name__)

VIGENCIA_VERIFICACION = timedelta(hours=24)
VIGENCIA_RECUPERACION = timedelta(minutes=30)
ESPERA_ENTRE_CORREOS = timedelta(minutes=2)


def huella(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def _vigente(expira: str | None) -> bool:
    return bool(expira) and datetime.fromisoformat(str(expira)) > _ahora()


def sello(password_hash: str | None) -> str:
    """Huella corta de la contraseña guardada: si cambia, las sesiones abiertas con la anterior se cierran."""
    return hashlib.sha256(str(password_hash or "").encode("utf-8")).hexdigest()[:16]


class ModelClientes(ModelBase):

    @staticmethod
    def _publico(r: dict[str, Any]) -> dict[str, Any]:
        return {"id": r["id"], "nombre": r["nombre"], "email": r["email"], "telefono": r["telefono"],
                "verificado": bool(r.get("verificado")), "sello": sello(r.get("password_hash"))}

    def _por_email(self, email: str) -> dict[str, Any] | None:
        registros = self.supabase.table("clientes").select("*").ilike("email", email.strip()).execute().data or []
        # ilike trata «_» y «%» como comodines: se confirma que sea exactamente el mismo correo
        exactos = [r for r in registros if r["email"].lower() == email.strip().lower()]
        return exactos[0] if exactos else None

    def buscar(self, id_num: int) -> dict[str, Any] | None:
        try:
            registros = self.supabase.table("clientes").select("*").eq("id", int(id_num)).execute().data or []
            return self._publico(registros[0]) if registros else None
        except Exception as error:
            logger.error("ERROR 3101: %s", error)
            return None

    def correo_existe(self, email: str) -> bool:
        try:
            return self._por_email(email) is not None
        except Exception as error:
            logger.error("ERROR 3102: %s", error)
            return True

    def registrar(self, nombre: str, email: str, telefono: str, password: str) -> str | None:
        """Crea la cuenta sin verificar y regresa el token del enlace de verificación."""
        try:
            token = secrets.token_urlsafe(32)
            datos = {"nombre": nombre, "email": email.strip().lower(), "telefono": telefono,
                     "password_hash": hash_password(password), "verificado": False,
                     "verificacion_hash": huella(token),
                     "verificacion_expira": (_ahora() + VIGENCIA_VERIFICACION).isoformat()}
            return token if self.supabase.table("clientes").insert(datos).execute().data else None
        except Exception as error:
            logger.error("ERROR 3103: %s", error)
            return None

    def nuevo_token_verificacion(self, email: str) -> tuple[str, str] | None:
        """Reenvío del correo de verificación (máximo uno cada 2 minutos). Regresa (token, nombre)."""
        try:
            registro = self._por_email(email)
            if not registro or registro.get("verificado"):
                return None
            expira = registro.get("verificacion_expira")
            if expira and datetime.fromisoformat(expira) - VIGENCIA_VERIFICACION > _ahora() - ESPERA_ENTRE_CORREOS:
                return None
            token = secrets.token_urlsafe(32)
            self.supabase.table("clientes").update({
                "verificacion_hash": huella(token),
                "verificacion_expira": (_ahora() + VIGENCIA_VERIFICACION).isoformat(),
            }).eq("id", registro["id"]).execute()
            return token, registro["nombre"]
        except Exception as error:
            logger.error("ERROR 3104: %s", error)
            return None

    def verificar(self, token: str) -> dict[str, Any] | None:
        """Marca la cuenta como verificada si el enlace es válido y no ha vencido.

        El enlace sigue sirviendo hasta que vence (solo para confirmar, no para entrar): algunos correos
        (Outlook, antivirus) abren los enlaces antes que la persona, y así no le aparece «enlace no válido».
        """
        try:
            if not token:
                return None
            registros = self.supabase.table("clientes").select("*").eq("verificacion_hash", huella(token)).execute().data or []
            if not registros or not _vigente(registros[0].get("verificacion_expira")):
                return None
            registro = registros[0]
            if not registro.get("verificado"):
                self.supabase.table("clientes").update({"verificado": True}).eq("id", registro["id"]).execute()
                registro["verificado"] = True
            return self._publico(registro)
        except Exception as error:
            logger.error("ERROR 3105: %s", error)
            return None

    def autenticar(self, email: str, password: str) -> dict[str, Any] | None:
        """Regresa el cliente si el correo y la contraseña coinciden (verificado o no: lo decide el controlador)."""
        try:
            registro = self._por_email(email)
            if registro and verificar_password(password, registro.get("password_hash")):
                return self._publico(registro)
            return None
        except Exception as error:
            logger.error("ERROR 3106: %s", error)
            return None

    def token_recuperacion(self, email: str) -> tuple[str, str] | None:
        """Guarda la huella de un enlace para cambiar la contraseña (30 min). Regresa (token, nombre).

        La contraseña actual sigue sirviendo: si alguien pide la recuperación de un correo ajeno,
        el dueño no pierde el acceso.
        """
        try:
            registro = self._por_email(email)
            if not registro:
                return None
            expira = registro.get("recuperacion_expira")
            if expira and datetime.fromisoformat(expira) - VIGENCIA_RECUPERACION > _ahora() - ESPERA_ENTRE_CORREOS:
                return None
            token = secrets.token_urlsafe(32)
            self.supabase.table("clientes").update({
                "recuperacion_hash": huella(token),
                "recuperacion_expira": (_ahora() + VIGENCIA_RECUPERACION).isoformat(),
            }).eq("id", registro["id"]).execute()
            return token, registro["nombre"]
        except Exception as error:
            logger.error("ERROR 3107: %s", error)
            return None

    def por_token_recuperacion(self, token: str) -> dict[str, Any] | None:
        try:
            if not token:
                return None
            registros = self.supabase.table("clientes").select("*").eq("recuperacion_hash", huella(token)).execute().data or []
            if not registros or not _vigente(registros[0].get("recuperacion_expira")):
                return None
            return self._publico(registros[0])
        except Exception as error:
            logger.error("ERROR 3108: %s", error)
            return None

    def restablecer(self, token: str, password: str) -> dict[str, Any] | None:
        """Cambia la contraseña con un enlace vigente. Quien abrió el enlace demostró que el correo es suyo,
        así que la cuenta también queda verificada."""
        try:
            cliente = self.por_token_recuperacion(token)
            if cliente is None:
                return None
            nuevo_hash = hash_password(password)
            self.supabase.table("clientes").update({
                "password_hash": nuevo_hash, "recuperacion_hash": None, "recuperacion_expira": None,
                "verificado": True, "verificacion_hash": None, "verificacion_expira": None,
            }).eq("id", cliente["id"]).execute()
            cliente.update({"verificado": True, "sello": sello(nuevo_hash)})
            return cliente
        except Exception as error:
            logger.error("ERROR 3109: %s", error)
            return None

    def listar(self) -> list[dict[str, Any]]:
        """Cuentas de clientes para el panel (sin hashes ni tokens)."""
        try:
            registros = (self.supabase.table("clientes").select("id, nombre, email, telefono, verificado, created_at")
                         .order("created_at", desc=True).execute().data or [])
            return [dict(r) for r in registros]
        except Exception as error:
            logger.error("ERROR 3110: %s", error)
            return []
