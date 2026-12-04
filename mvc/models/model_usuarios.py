"""Modelo de la tabla usuarios (RF-01 a RF-04) y validación de credenciales (login)."""
import logging
from typing import Any

from mvc.models.model_base import ModelBase, hash_password, verificar_password

logger = logging.getLogger(__name__)

ROLES = ("admin", "empleado")


class ModelUsuarios(ModelBase):

    def listar(self) -> list[dict[str, Any]]:
        try:
            # SELECT id, email, rol, created_at FROM usuarios ORDER BY created_at;
            registros = self.supabase.table("usuarios").select("id, email, rol, created_at").order("created_at").execute().data or []
            return [self.firmar(dict(r)) for r in registros]
        except Exception as error:
            logger.error("ERROR 501: %s", error)
            return []

    def buscar(self, id_usuario: str) -> dict[str, Any] | None:
        try:
            id_num = self.validar_hash(id_usuario)
            if id_num is None:
                return None
            registros = self.supabase.table("usuarios").select("id, email, rol, created_at").eq("id", id_num).execute().data or []
            return self.firmar(dict(registros[0])) if registros else None
        except Exception as error:
            logger.error("ERROR 502: %s", error)
            return None

    def correo_existe(self, email: str, excepto_id: int | None = None) -> bool:
        try:
            registros = self.supabase.table("usuarios").select("id").ilike("email", email).execute().data or []
            return any(r["id"] != excepto_id for r in registros)
        except Exception as error:
            logger.error("ERROR 503: %s", error)
            return True

    def insertar(self, email: str, password: str, rol: str = "admin") -> bool:
        try:
            datos = {"email": email.lower(), "password_hash": hash_password(password), "rol": rol or "admin"}
            return bool(self.supabase.table("usuarios").insert(datos).execute().data)
        except Exception as error:
            logger.error("ERROR 504: %s", error)
            return False

    def actualizar(self, id_usuario: str, email: str, rol: str, password: str = "") -> bool:
        try:
            id_num = self.validar_hash(id_usuario)
            if id_num is None:
                return False
            datos: dict[str, Any] = {"email": email.lower(), "rol": rol}
            if password:
                datos["password_hash"] = hash_password(password)
            return bool(self.supabase.table("usuarios").update(datos).eq("id", id_num).execute().data)
        except Exception as error:
            logger.error("ERROR 505: %s", error)
            return False

    def borrar(self, id_usuario: str) -> bool:
        try:
            id_num = self.validar_hash(id_usuario)
            if id_num is None:
                return False
            self.supabase.table("sesiones_abiertas").delete().eq("usuario_id", id_num).execute()
            return bool(self.supabase.table("usuarios").delete().eq("id", id_num).execute().data)
        except Exception as error:
            logger.error("ERROR 506: %s", error)
            return False

    def autenticar(self, email: str, password: str) -> dict[str, Any] | None:
        """RF01: regresa el usuario si el correo y la contraseña coinciden."""
        try:
            registros = self.supabase.table("usuarios").select("id, email, rol, password_hash").ilike("email", email.strip()).execute().data or []
            for registro in registros:
                if verificar_password(password, registro.get("password_hash")):
                    return {"id": registro["id"], "email": registro["email"], "rol": registro["rol"]}
            return None
        except Exception as error:
            logger.error("ERROR 507: %s", error)
            return None
