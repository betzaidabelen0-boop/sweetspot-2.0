"""Mi perfil: datos de la cuenta, sesiones abiertas y avisos por correo (para admin y empleado)."""
import logging
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import web

from mvc.controllers.admin.base import fecha_corta, render, requiere_sesion, sesion, validar_csrf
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


def pantalla(aviso: str = "") -> Any:
    usuario = requiere_sesion()
    datos = ModelUsuarios().perfil(int(usuario["usuario_id"])) or {"email": usuario["email"], "rol": usuario["rol"]}
    token = sesion().get("token")
    sesiones = [{"inicio": hora(s.get("created_at")), "expira": hora(s.get("expira")), "actual": s.get("token") == token}
                for s in ModelSesiones().de_usuario(int(usuario["usuario_id"]))]
    pendientes = len(ModelReservaciones().listar(estado="pendiente"))
    vista = {"datos": datos, "alta": fecha_corta(datos.get("created_at")), "sesiones": sesiones,
             "pendientes": pendientes, "correo_listo": correo_configurado(), "aviso": aviso}
    return render.perfil.perfil(vista)


class Perfil:

    def GET(self) -> Any:
        return pantalla()

    def POST(self) -> Any:
        usuario = requiere_sesion()
        entrada = web.input(csrf="", accion="", avisos="")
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
        raise web.seeother("/admin/perfil")
