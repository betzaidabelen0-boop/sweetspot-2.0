"""Avisos por correo (Brevo): al cliente cuando cambia su reservación y al equipo cuando llega una nueva.

Se envían en un hilo aparte para que la página no espere a Brevo; si el correo no está configurado
o falla, solo se registra en el log y el sistema sigue funcionando.
"""
import logging
import threading
from html import escape
from typing import Any

from mvc.models.model_correo import correo_configurado, enviar_correo
from mvc.models.model_usuarios import ModelUsuarios

logger = logging.getLogger(__name__)

TEXTOS = {
    "pendiente": ("Recibimos tu solicitud", "Recibimos tu solicitud de mesa de dulces. La revisaremos y te avisaremos "
                                             "por este medio cuando quede confirmada."),
    "confirmada": ("Tu reservación está confirmada", "¡Listo! Tu fecha quedó apartada. Nos pondremos en contacto "
                                                      "contigo para los últimos detalles del montaje."),
    "rechazada": ("No pudimos aceptar tu reservación", "Lo sentimos, no podremos atender tu evento en esa fecha. "
                                                        "Puedes elegir otra fecha disponible en nuestro sitio."),
    "cancelada": ("Tu reservación fue cancelada", "Tu reservación quedó cancelada y la fecha se liberó. "
                                                   "Si fue un error, comunícate con nosotros."),
    "completada": ("¡Gracias por elegir SweetsPot!", "Esperamos que tu evento haya sido un éxito. "
                                                      "Nos encantará acompañarte de nuevo."),
}


def _en_segundo_plano(destino: str, asunto: str, html: str) -> None:
    threading.Thread(target=enviar_correo, args=(destino, asunto, html), daemon=True).start()


def _caja(titulo: str, parrafo: str, filas: list[tuple[str, str]]) -> str:
    tabla = "".join(f'<tr><td style="padding:4px 12px 4px 0;color:#786f6b">{escape(a)}</td>'
                    f'<td style="padding:4px 0"><strong>{escape(b)}</strong></td></tr>' for a, b in filas if b)
    return (f'<div style="font-family:Arial,sans-serif;color:#2f2928;max-width:520px">'
            f'<h2 style="color:#73324f">{escape(titulo)}</h2><p>{escape(parrafo)}</p>'
            f'<table style="font-size:14px">{tabla}</table>'
            f'<p style="color:#786f6b;font-size:12px;margin-top:24px">SweetsPot · Mesas de dulces para tu evento</p></div>')


def avisar_cliente(r: dict[str, Any], estado: str, motivo: str = "") -> bool:
    """Manda al cliente el estado de su reservación. Regresa True si se intentó enviar."""
    correo = (r.get("cliente_correo") or "").strip()
    if not correo or estado not in TEXTOS or not correo_configurado():
        return False
    titulo, parrafo = TEXTOS[estado]
    total = float(r.get("total_estimado") or 0)
    html = _caja(f"Hola {r.get('cliente_nombre', '')}: {titulo.lower()}", parrafo, [
        ("Evento", r.get("nombre_evento") or r.get("tipo_evento") or ""),
        ("Fecha", str(r.get("fecha_texto") or r.get("fecha_evento") or "")),
        ("Hora", str(r.get("hora_inicio") or "")[:5]),
        ("Total estimado", f"${total:,.0f} MXN" if total else ""),
        ("Motivo", motivo),
    ])
    _en_segundo_plano(correo, f"SweetsPot: {titulo}", html)
    return True


def avisar_equipo(r: dict[str, Any], enlace: str) -> None:
    """Avisa de una reservación nueva a los usuarios que activaron los avisos en su perfil."""
    if not correo_configurado():
        return
    html = _caja("Llegó una reservación nueva", "Entra al panel para confirmarla o rechazarla.", [
        ("Cliente", r.get("cliente_nombre", "")), ("Teléfono", r.get("cliente_telefono", "")),
        ("Evento", r.get("tipo_evento", "")), ("Fecha", str(r.get("fecha_evento") or "")),
        ("Hora", str(r.get("hora_inicio") or "")[:5]), ("Ver en el panel", enlace),
    ])
    for correo in ModelUsuarios().correos_con_avisos():
        _en_segundo_plano(correo, "SweetsPot: nueva reservación", html)


def avisar_cancelacion(r: dict[str, Any], motivo: str, enlace: str) -> None:
    """El cliente canceló: se avisa a todo el personal (admin y empleados), tengan o no activados los avisos."""
    if not correo_configurado():
        return
    html = _caja("Un cliente canceló su reservación", "La fecha ya quedó libre en el calendario.", [
        ("Cliente", r.get("cliente_nombre", "")), ("Teléfono", r.get("cliente_telefono", "")),
        ("Evento", r.get("nombre_evento") or r.get("tipo_evento") or ""),
        ("Fecha", str(r.get("fecha_texto") or r.get("fecha_evento") or "")),
        ("Hora", str(r.get("hora_inicio") or "")[:5]), ("Motivo", motivo), ("Ver en el panel", enlace),
    ])
    for usuario in ModelUsuarios().listar():
        _en_segundo_plano(usuario["email"], "SweetsPot: reservación cancelada por el cliente", html)
