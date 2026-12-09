"""Herramientas compartidas por los controladores del panel de administración.

RNT01: requiere_sesion() valida en cada petición que exista la sesión de web.py y que su
token siga registrado (y vigente) en la tabla sesiones_abiertas de Supabase.
"""
import logging
import secrets
from datetime import datetime
from typing import Any

import web

from mvc.models.model_sesiones import ModelSesiones

logger = logging.getLogger(__name__)


def sesion() -> Any:
    return web.config._session


def usuario_actual() -> dict[str, Any]:
    return {"email": sesion().get("email") or "", "rol": sesion().get("rol") or "",
            "usuario_id": sesion().get("usuario_id"), "nombre": sesion().get("nombre") or "",
            "foto": sesion().get("foto") or ""}


def es_admin() -> bool:
    return sesion().get("rol") == "admin"


def csrf_token() -> str:
    """Token anti-CSRF que se manda oculto en cada formulario del panel."""
    if not sesion().get("csrf"):
        sesion().csrf = secrets.token_urlsafe(32)
    return sesion().csrf


def iniciales(texto: str) -> str:
    """«Alejandro Rodríguez» → AR; si no hay nombre, las dos primeras letras del correo."""
    partes = texto.split()
    if len(partes) >= 2 and "@" not in texto:
        return (partes[0][0] + partes[1][0]).upper()
    return (texto[:2] or "SP").upper()


render = web.template.render("mvc/views/admin", base="template", globals={
    "usuario_actual": usuario_actual, "es_admin": es_admin, "csrf_token": csrf_token, "iniciales": iniciales, "str": str,
})
render_simple = web.template.render("mvc/views/admin", globals={"csrf_token": csrf_token})


def requiere_sesion() -> dict[str, Any]:
    """Si no hay sesión válida redirige inmediatamente a /login."""
    try:
        token = sesion().get("token")
        if token and ModelSesiones().validar(token):
            # Entró con una contraseña temporal: solo puede ir a cambiarla.
            if sesion().get("debe_cambiar") and web.ctx.path != "/admin/cambiar_password":
                raise web.seeother("/admin/cambiar_password")
            return usuario_actual()
    except web.HTTPError:
        raise
    except Exception as error:
        logger.error("ERROR 1001: %s", error)
    sesion().kill()
    raise web.seeother("/login")


def requiere_admin() -> dict[str, Any]:
    """Solo el rol «admin» gestiona usuarios; el rol «empleado» ve un aviso de acceso restringido."""
    usuario = requiere_sesion()
    if usuario["rol"] != "admin":
        logger.warning("ERROR 1003: %s intentó entrar a %s sin permiso", usuario["email"], web.ctx.path)
        raise web.forbidden(str(mensaje("Acceso restringido", "Tu rol no tiene permiso para esta sección.",
                                        "/admin", "Regresar al inicio", "error")))
    return usuario


def validar_csrf(entrada: Any) -> None:
    esperado = sesion().get("csrf")
    recibido = getattr(entrada, "csrf", "") or ""
    if not esperado or not secrets.compare_digest(str(esperado), str(recibido)):
        logger.warning("ERROR 1002: token CSRF inválido")
        raise web.seeother("/login")


def mensaje(titulo: str, texto: str, enlace: str, texto_enlace: str, tipo: str = "exito", activo: str = "") -> Any:
    """Pantalla de resultado: "Producto insertado correctamente", "Producto no encontrado", etc."""
    return render.mensaje({"titulo": titulo, "texto": texto, "enlace": enlace,
                           "texto_enlace": texto_enlace, "tipo": tipo, "activo": activo})


def texto(entrada: Any, campo: str) -> str:
    return str(getattr(entrada, campo, "") or "").strip()


def numero(valor: str, entero: bool = False) -> float | int | None:
    try:
        return int(valor) if entero else float(valor)
    except (TypeError, ValueError):
        return None


def fecha_valida(valor: str) -> bool:
    try:
        datetime.strptime(valor, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def hora_valida(valor: str) -> bool:
    try:
        datetime.strptime(valor[:5], "%H:%M")
        return True
    except ValueError:
        return False


def dinero(n: float | int | None) -> str:
    n = float(n or 0)
    return f"{n:,.0f}" if n == int(n) else f"{n:,.2f}"


def fecha_corta(valor: str | None) -> str:
    meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    try:
        f = datetime.strptime(str(valor)[:10], "%Y-%m-%d")
        return f"{f.day} {meses[f.month - 1]} {f.year}"
    except ValueError:
        return str(valor or "")
