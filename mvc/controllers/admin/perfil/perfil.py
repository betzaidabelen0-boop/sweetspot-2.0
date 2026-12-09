"""Mi perfil: nombre y foto, datos de la cuenta, sesiones abiertas y avisos por correo (admin y empleado)."""
import logging
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import web

from mvc.controllers.admin.base import fecha_corta, render, requiere_sesion, sesion, validar_csrf
from mvc.models.model_archivos import ErrorArchivo, borrar_foto, guardar_foto, hay_archivo
from mvc.models.model_correo import correo_configurado
from mvc.models.model_reservaciones import ModelReservaciones
from mvc.models.model_sesiones import ModelSesiones
from mvc.models.model_usuarios import ModelUsuarios

logger = logging.getLogger(__name__)


def hora(valor: Any) -> str:
    """Fecha y hora de Supabase (UTC) en hora del centro de México."""
    try:
        local = datetime.fromisoformat(str(valor)).astimezone(ZoneInfo("America/Mexico_City"))
        return f"{fecha_corta(local.date().isoformat())}, {local:%H:%M}"
    except (TypeError, ValueError):
        return "—"


MAX_NOMBRE = 60


def pantalla(aviso: str = "", error: str = "") -> Any:
    usuario = requiere_sesion()
    datos = ModelUsuarios().perfil(int(usuario["usuario_id"])) or {"email": usuario["email"], "rol": usuario["rol"]}
    token = sesion().get("token")
    sesiones = [{"inicio": hora(s.get("created_at")), "expira": hora(s.get("expira")), "actual": s.get("token") == token}
                for s in ModelSesiones().de_usuario(int(usuario["usuario_id"]))]
    pendientes = len(ModelReservaciones().listar(estado="pendiente"))
    vista = {"datos": datos, "alta": fecha_corta(datos.get("created_at")), "sesiones": sesiones,
             "pendientes": pendientes, "correo_listo": correo_configurado(), "aviso": aviso, "error": error}
    return render.perfil.perfil(vista)


class Perfil:

    def GET(self) -> Any:
        return pantalla()

    def POST(self) -> Any:
        usuario = requiere_sesion()
        entrada = web.input(csrf="", accion="", avisos="", nombre="", foto={})
        validar_csrf(entrada)
        id_num = int(usuario["usuario_id"])
        if entrada.accion == "cerrar_otras":
            cerradas = ModelSesiones().cerrar_otras(id_num, sesion().get("token") or "")
            return pantalla(f"Se cerraron {cerradas} sesiones en otros dispositivos." if cerradas
                            else "No tenías sesiones abiertas en otros dispositivos.")
        if entrada.accion == "avisos":
            activos = entrada.avisos == "1"
            if ModelUsuarios().cambiar_avisos(id_num, activos):
                return pantalla("Te avisaremos por correo de cada reservación nueva." if activos
                                else "Ya no recibirás avisos de reservaciones nuevas.")
            return pantalla("No se pudo guardar la preferencia. Revisa que se haya ejecutado la migración del perfil.")
        if entrada.accion in ("datos", "quitar_foto"):
            return guardar_datos(id_num, entrada)
        raise web.seeother("/admin/perfil")


def guardar_datos(id_num: int, entrada: Any) -> Any:
    """Cambia el nombre para mostrar y la foto (en Supabase Storage, igual que las de productos)."""
    actual = ModelUsuarios().perfil(id_num) or {}
    if not actual.get("editable"):
        return pantalla(error="Falta ejecutar database/migracion_perfil.sql en Supabase.")
    if entrada.accion == "quitar_foto":
        if ModelUsuarios().cambiar_datos(id_num, {"foto": None}):
            borrar_foto(actual.get("foto"))
            sesion().foto = ""
            return pantalla("Quitaste tu foto de perfil.")
        return pantalla(error="No se pudo quitar la foto, intenta de nuevo.")

    nombre = " ".join(str(entrada.nombre or "").split())
    if len(nombre) > MAX_NOMBRE:
        return pantalla(error=f"El nombre no debe pasar de {MAX_NOMBRE} caracteres.")
    datos: dict[str, Any] = {"nombre": nombre or None}
    nueva = ""
    if hay_archivo(entrada.foto):
        try:
            nueva = guardar_foto(entrada.foto)
        except ErrorArchivo as problema:
            return pantalla(error=str(problema))
        datos["foto"] = nueva
    if not ModelUsuarios().cambiar_datos(id_num, datos):
        borrar_foto(nueva)
        logger.error("ERROR 1801: no se guardó el perfil del usuario %s", id_num)
        return pantalla(error="No se pudieron guardar tus datos, intenta de nuevo.")
    if nueva:
        borrar_foto(actual.get("foto"))
        sesion().foto = nueva
    sesion().nombre = nombre
    return pantalla("Tus datos se guardaron.")
