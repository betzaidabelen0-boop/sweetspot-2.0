-- =====================================================================
-- SweetsPot · OPCIONAL: borrar los horarios de ejemplo que creaba una versión
-- anterior de schema.sql (viernes a domingo, 12:00–16:00 y 17:00–21:00).
--
-- 1) Ejecuta primero SOLO el SELECT y revisa la lista: si alguno lo creó el
--    administrador a propósito, no ejecutes el DELETE (o bórralos uno por uno
--    desde el panel).
-- 2) El DELETE no toca horarios con pedidos ni con reservaciones ligadas.
-- =====================================================================

-- 1) Revisar
select id, fecha, hora_inicio, hora_fin, pedidos_actuales, estado, created_at
from public.horarios_disponibles h
where extract(isodow from h.fecha) in (5, 6, 7)
  and (h.hora_inicio, h.hora_fin) in (('12:00'::time, '16:00'::time), ('17:00'::time, '21:00'::time))
  and h.pedidos_actuales = 0
  and not exists (select 1 from public.reservaciones r where r.horario_id = h.id)
order by fecha, hora_inicio;

-- 2) Borrar (quita los guiones de las líneas de abajo para ejecutarlo)
-- delete from public.horarios_disponibles h
-- where extract(isodow from h.fecha) in (5, 6, 7)
--   and (h.hora_inicio, h.hora_fin) in (('12:00'::time, '16:00'::time), ('17:00'::time, '21:00'::time))
--   and h.pedidos_actuales = 0
--   and not exists (select 1 from public.reservaciones r where r.horario_id = h.id);
