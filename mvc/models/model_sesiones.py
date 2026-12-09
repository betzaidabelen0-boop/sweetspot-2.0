"""Modelo de la tabla sesiones_abiertas (RNT01 / RTT05)."""
import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from mvc.models.model_base import ModelBase

logger = logging.getLogger(__name__)

DURACION = timedelta(hours=8)


class ModelSesiones(ModelBase):

    def abrir(self, usuario_id: int, email: str) -> str | None:
        """Genera un token aleatorio, lo registra en Supabase y lo regresa."""
        try:
            token = secrets.token_urlsafe(48)
            expira = (datetime.now(timezone.utc) + DURACION).isoformat()
            datos = {"token": token, "usuario_id": usuario_id, "email": email, "expira": expira}
            self.supabase.table("sesiones_abiertas").insert(datos).execute()
            return token
        except Exception as error:
            logger.error("ERROR 601: %s", error)
            return None

    def validar(self, token: str | None) -> bool:
        """El token debe existir en sesiones_abiertas y no haber expirado."""
        try:
            if not token:
                return False
            ahora = datetime.now(timezone.utc).isoformat()
            registros = (self.supabase.table("sesiones_abiertas").select("id")
                         .eq("token", token).gt("expira", ahora).execute().data or [])
            return len(registros) == 1
        except Exception as error:
            logger.error("ERROR 602: %s", error)
            return False

    def cerrar(self, token: str | None) -> None:
        try:
            if token:
                self.supabase.table("sesiones_abiertas").delete().eq("token", token).execute()
            # Limpieza de sesiones vencidas
            ahora = datetime.now(timezone.utc).isoformat()
            self.supabase.table("sesiones_abiertas").delete().lt("expira", ahora).execute()
        except Exception as error:
            logger.error("ERROR 603: %s", error)

    def cerrar_de_usuario(self, usuario_id: int) -> None:
        """Borra todas las sesiones de un usuario (cuando cambia su rol o su contraseña)."""
        try:
            self.supabase.table("sesiones_abiertas").delete().eq("usuario_id", usuario_id).execute()
        except Exception as error:
            logger.error("ERROR 604: %s", error)

    def de_usuario(self, usuario_id: int) -> list[dict[str, Any]]:
        """Sesiones vigentes del usuario (una por navegador o dispositivo donde entró)."""
        try:
            ahora = datetime.now(timezone.utc).isoformat()
            return (self.supabase.table("sesiones_abiertas").select("token, created_at, expira")
                    .eq("usuario_id", usuario_id).gt("expira", ahora).order("created_at", desc=True).execute().data or [])
        except Exception as error:
            logger.error("ERROR 605: %s", error)
            return []

    def cerrar_otras(self, usuario_id: int, token_actual: str) -> int:
        """Cierra todas las sesiones del usuario menos la actual; regresa cuántas cerró."""
        try:
            borradas = (self.supabase.table("sesiones_abiertas").delete()
                        .eq("usuario_id", usuario_id).neq("token", token_actual).execute().data or [])
            return len(borradas)
        except Exception as error:
            logger.error("ERROR 606: %s", error)
            return 0
