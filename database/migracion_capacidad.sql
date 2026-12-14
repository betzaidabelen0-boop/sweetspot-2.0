-- SweetSpot · Capacidad del equipo (montajes por día)
-- Ejecutar una sola vez en Supabase → SQL Editor. Se puede repetir sin problema.

create table if not exists public.configuracion (
    id                    smallint primary key default 1 check (id = 1),
    montajes_max_por_dia  integer  not null default 2  check (montajes_max_por_dia > 0),
    anticipacion_min_dias integer  not null default 15 check (anticipacion_min_dias >= 0)
);

insert into public.configuracion (id) values (1) on conflict (id) do nothing;

-- El sitio usa la llave pública de Supabase: con RLS activo y sin políticas, no podría leer esta tabla
-- (igual que pasó con usuarios y sesiones). Cuando se cambie a la llave secreta, se puede volver a activar.
alter table public.configuracion disable row level security;

-- Para cambiar el límite (ejemplo: 3 montajes por día):
-- update public.configuracion set montajes_max_por_dia = 3 where id = 1;
