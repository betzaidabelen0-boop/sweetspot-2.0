"""Modelo de la tabla reservaciones (RF-17 a RF-20)."""
import logging
from datetime import datetime, timezone
from typing import Any

from mvc.models.model_base import ModelBase

logger = logging.getLogger(__name__)

ESTADOS = ("pendiente", "confirmada", "rechazada", "cancelada", "completada")
# Estas no ocupan al equipo: no cuentan para el límite de montajes por día
NO_OCUPAN = ("rechazada", "cancelada")
CAMPOS = ("cliente_nombre", "cliente_telefono", "cliente_correo", "nombre_evento", "tipo_evento", "estilo",
          "fecha_evento", "hora_inicio", "hora_fin", "num_invitados", "ubicacion", "ciudad", "municipio",
          "recinto", "codigo_postal", "tipo_espacio", "referencias", "paquete_id", "comentarios",
          "total_estimado", "estado", "horario_id", "cliente_id")


class ModelReservaciones(ModelBase):

    def _preparar(self, registro: dict[str, Any]) -> dict[str, Any]:
        fila = dict(registro)
        fila["paquete"] = (fila.pop("paquetes", None) or {}).get("nombre", "")
        fila["horario_num"] = fila.get("horario_id")
        fila["hora_inicio"] = str(fila.get("hora_inicio") or "")[:5]
        fila["hora_fin"] = str(fila.get("hora_fin") or "")[:5]
        return self.firmar(fila, "paquete_id", "horario_id")

    def listar(self, estado: str = "", desde: str | None = None, hasta: str | None = None) -> list[dict[str, Any]]:
        try:
            # SELECT reservaciones.*, paquetes.nombre FROM reservaciones LEFT JOIN paquetes ... ORDER BY fecha_evento;
            consulta = self.supabase.table("reservaciones").select("*, paquetes(nombre)")
            if estado:
                consulta = consulta.eq("estado", estado)
            if desde:
                consulta = consulta.gte("fecha_evento", desde)
            if hasta:
                consulta = consulta.lte("fecha_evento", hasta)
            registros = consulta.order("fecha_evento").order("hora_inicio").execute().data or []
            return [self._preparar(r) for r in registros]
        except Exception as error:
            logger.error("ERROR 901: %s", error)
            return []

    def contar_por_fecha(self, desde: str, hasta: str) -> dict[str, int]:
        """Montajes (reservaciones que siguen en pie) por día, para el límite diario del equipo."""
        try:
            registros = (self.supabase.table("reservaciones").select("fecha_evento, estado")
                         .gte("fecha_evento", desde).lte("fecha_evento", hasta).execute().data or [])
            conteo: dict[str, int] = {}
            for r in registros:
                if r.get("estado") not in NO_OCUPAN:
                    fecha = str(r["fecha_evento"])[:10]
                    conteo[fecha] = conteo.get(fecha, 0) + 1
            return conteo
        except Exception as error:
            logger.error("ERROR 906: %s", error)
            return {}

    def buscar(self, id_reservacion: str) -> dict[str, Any] | None:
        try:
            id_num = self.validar_hash(id_reservacion)
            if id_num is None:
                return None
            registros = self.supabase.table("reservaciones").select("*, paquetes(nombre)").eq("id", id_num).execute().data or []
            return self._preparar(registros[0]) if registros else None
        except Exception as error:
            logger.error("ERROR 902: %s", error)
            return None

    def _datos(self, valores: dict[str, Any]) -> dict[str, Any]:
        datos = {c: valores[c] for c in CAMPOS if c in valores}
        for campo in ("paquete_id", "horario_id"):
            if campo in datos:
                datos[campo] = self.validar_hash(datos[campo]) if datos[campo] else None
        return datos

    def insertar(self, valores: dict[str, Any]) -> str | None:
        """Regresa el id firmado de la reservación nueva."""
        try:
            registros = self.supabase.table("reservaciones").insert(self._datos(valores)).execute().data or []
            return self.generar_hash(int(registros[0]["id"])) if registros else None
        except Exception as error:
            logger.error("ERROR 903: %s", error)
            return None

    def actualizar(self, id_reservacion: str, valores: dict[str, Any]) -> bool:
        try:
            id_num = self.validar_hash(id_reservacion)
            if id_num is None:
                return False
            datos = self._datos(valores)
            datos["updated_at"] = datetime.now(timezone.utc).isoformat()  # cuándo cambió (p. ej. para ocultar rechazadas)
            return bool(self.supabase.table("reservaciones").update(datos).eq("id", id_num).execute().data)
        except Exception as error:
            logger.error("ERROR 904: %s", error)
            return False

    def borrar(self, id_reservacion: str) -> bool:
        try:
            id_num = self.validar_hash(id_reservacion)
            if id_num is None:
                return False
            return bool(self.supabase.table("reservaciones").delete().eq("id", id_num).execute().data)
        except Exception as error:
            logger.error("ERROR 905: %s", error)
            return False

    def de_cliente(self, cliente_id: int) -> list[dict[str, Any]]:
        """Reservaciones de una cuenta de cliente, de la más próxima a la más lejana."""
        try:
            registros = (self.supabase.table("reservaciones").select("*, paquetes(nombre)")
                         .eq("cliente_id", int(cliente_id)).order("fecha_evento", desc=True).execute().data or [])
            return [self._preparar(r) for r in registros]
        except Exception as error:
            logger.error("ERROR 907: %s", error)
            return []

    def por_cliente(self) -> dict[int, int]:
        """Cuántas reservaciones tiene cada cuenta (para la lista de clientes del panel)."""
        try:
            registros = self.supabase.table("reservaciones").select("cliente_id").execute().data or []
            conteo: dict[int, int] = {}
            for r in registros:
                if r.get("cliente_id"):
                    conteo[int(r["cliente_id"])] = conteo.get(int(r["cliente_id"]), 0) + 1
            return conteo
        except Exception as error:
            logger.error("ERROR 908: %s", error)
            return {}

    # ---- Historial: quién cambió el estado, cuándo y por qué (tabla reservacion_historial) ----

    def registrar_cambio(self, id_reservacion: str, anterior: str, nuevo: str, autor: str, motivo: str = "") -> None:
        try:
            id_num = self.validar_hash(id_reservacion)
            if id_num is None:
                return
            self.supabase.table("reservacion_historial").insert({
                "reservacion_id": id_num, "estado_anterior": anterior, "estado_nuevo": nuevo,
                "autor": autor[:120], "motivo": (motivo or None)}).execute()
        except Exception as error:
            # Si aún no se ejecuta la migración, el cambio de estado sigue funcionando sin historial
            logger.error("ERROR 909: %s", error)

    def historial(self, id_reservacion: str) -> list[dict[str, Any]]:
        try:
            id_num = self.validar_hash(id_reservacion)
            if id_num is None:
                return []
            return (self.supabase.table("reservacion_historial").select("*").eq("reservacion_id", id_num)
                    .order("created_at", desc=True).execute().data or [])
        except Exception as error:
            logger.error("ERROR 910: %s", error)
            return []

    def motivos(self, reservaciones: list[dict[str, Any]]) -> dict[str, str]:
        """Último motivo escrito para cada reservación rechazada o cancelada (por id firmado)."""
        cerradas = {self.validar_hash(r["id"]): r["id"] for r in reservaciones if r.get("estado") in NO_OCUPAN}
        cerradas.pop(None, None)
        if not cerradas:
            return {}
        try:
            registros = (self.supabase.table("reservacion_historial").select("reservacion_id, estado_nuevo, motivo, created_at")
                         .in_("reservacion_id", list(cerradas)).order("created_at").execute().data or [])
            motivos: dict[str, str] = {}
            for h in registros:  # del más antiguo al más reciente: se queda el último
                if h.get("motivo") and h.get("estado_nuevo") in NO_OCUPAN:
                    motivos[cerradas[h["reservacion_id"]]] = h["motivo"]
            return motivos
        except Exception as error:
            logger.error("ERROR 911: %s", error)
            return {}
