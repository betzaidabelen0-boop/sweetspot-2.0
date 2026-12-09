"""Modelo de la tabla usuarios (RF-01 a RF-04) y validación de credenciales (login)."""
import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from mvc.models.model_base import ModelBase, hash_password, verificar_password

logger = logging.getLogger(__name__)

ROLES = ("admin", "empleado")

# Contraseña temporal para recuperar el acceso (sin letras que se confunden: 0/O, 1/l/I)
ALFABETO = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789"
VIGENCIA_TEMPORAL = timedelta(minutes=30)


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

    def perfil(self, id_num: int) -> dict[str, Any] | None:
        """Datos del usuario con sesión. select("*") funciona aunque falte alguna migración del perfil:
        «avisos» es None sin avisos_correo y «editable» es False sin las columnas nombre y foto."""
        try:
            registros = self.supabase.table("usuarios").select("*").eq("id", id_num).execute().data or []
            if not registros:
                return None
            r = registros[0]
            return {"id": r["id"], "email": r["email"], "rol": r["rol"], "created_at": r.get("created_at"),
                    "avisos": r.get("avisos_correo") if "avisos_correo" in r else None,
                    "editable": "nombre" in r and "foto" in r,
                    "nombre": r.get("nombre") or "", "foto": r.get("foto") or ""}
        except Exception as error:
            logger.error("ERROR 510: %s", error)
            return None

    def cambiar_datos(self, id_num: int, datos: dict[str, Any]) -> bool:
        """Guarda el nombre para mostrar y/o la foto de perfil."""
        try:
            permitidos = {c: datos[c] for c in ("nombre", "foto") if c in datos}
            return bool(self.supabase.table("usuarios").update(permitidos).eq("id", id_num).execute().data)
        except Exception as error:
            logger.error("ERROR 511: %s", error)
            return False

    def cambiar_avisos(self, id_num: int, activos: bool) -> bool:
        try:
            return bool(self.supabase.table("usuarios").update({"avisos_correo": activos}).eq("id", id_num).execute().data)
        except Exception as error:
            logger.error("ERROR 508: %s", error)
            return False

    def correos_con_avisos(self) -> list[str]:
        try:
            registros = self.supabase.table("usuarios").select("email").eq("avisos_correo", True).execute().data or []
            return [r["email"] for r in registros]
        except Exception as error:
            logger.error("ERROR 509: %s", error)
            return []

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
        """RF01: regresa el usuario si el correo y la contraseña (normal o temporal vigente) coinciden.

        "temporal": True indica que entró con la contraseña que se le mandó por correo.
        """
        try:
            # select("*"): funciona aunque aún no se hayan agregado las columnas de la contraseña temporal
            registros = self.supabase.table("usuarios").select("*").ilike("email", email.strip()).execute().data or []
            for registro in registros:
                usuario = {"id": registro["id"], "email": registro["email"], "rol": registro["rol"], "temporal": False,
                           "nombre": registro.get("nombre") or "", "foto": registro.get("foto") or ""}
                if verificar_password(password, registro.get("password_hash")):
                    return usuario
                expira = registro.get("temporal_expira")
                if expira and datetime.fromisoformat(expira) > datetime.now(timezone.utc) \
                        and verificar_password(password, registro.get("password_temporal_hash")):
                    self.supabase.table("usuarios").update({"password_temporal_hash": None, "temporal_expira": None}) \
                        .eq("id", registro["id"]).execute()
                    usuario["temporal"] = True
                    return usuario
            return None
        except Exception as error:
            logger.error("ERROR 507: %s", error)
            return None

    def generar_temporal(self, email: str) -> str | None:
        """Recuperación de contraseña: guarda el hash de una contraseña temporal (30 min) y la regresa.

        La contraseña actual NO se borra: si alguien pide la recuperación de un correo ajeno,
        el dueño puede seguir entrando con la suya.
        """
        try:
            registros = self.supabase.table("usuarios").select("*").ilike("email", email.strip()).execute().data or []
            if not registros:
                return None
            registro = registros[0]
            expira = registro.get("temporal_expira")
            # Evita mandar correos en ráfaga: una contraseña temporal cada 2 minutos como máximo
            if expira and datetime.fromisoformat(expira) - VIGENCIA_TEMPORAL > datetime.now(timezone.utc) - timedelta(minutes=2):
                return None
            temporal = "".join(secrets.choice(ALFABETO) for _ in range(10))
            datos = {"password_temporal_hash": hash_password(temporal),
                     "temporal_expira": (datetime.now(timezone.utc) + VIGENCIA_TEMPORAL).isoformat()}
            self.supabase.table("usuarios").update(datos).eq("id", registro["id"]).execute()
            return temporal
        except Exception as error:
            logger.error("ERROR 508: %s", error)
            return None

    def cambiar_password(self, id_usuario: int, password: str) -> bool:
        """El usuario cambia su propia contraseña (después de entrar con la temporal o cuando quiera)."""
        try:
            datos = {"password_hash": hash_password(password)}
            return bool(self.supabase.table("usuarios").update(datos).eq("id", int(id_usuario)).execute().data)
        except Exception as error:
            logger.error("ERROR 509: %s", error)
            return False
