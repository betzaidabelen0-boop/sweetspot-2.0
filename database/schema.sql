-- =====================================================================
-- SweetsPot · Tablas que faltan en Supabase
-- Ejecutar UNA vez en Supabase > SQL Editor. Es seguro volver a correrlo.
-- =====================================================================

-- RNT01 / RTT03: tokens de las sesiones activas del panel de administración
create table if not exists public.sesiones_abiertas (
    id          bigint generated always as identity primary key,
    token       text        not null unique,
    usuario_id  bigint      references public.usuarios(id) on delete cascade,
    email       text        not null,
    created_at  timestamptz not null default now(),
    expira      timestamptz not null default (now() + interval '8 hours')
);

-- RF-13 a RF-16: horarios disponibles para agendar
create table if not exists public.horarios_disponibles (
    id                bigint generated always as identity primary key,
    fecha             date    not null,
    hora_inicio       time    not null,
    hora_fin          time    not null,
    capacidad_maxima  integer not null default 1 check (capacidad_maxima >= 1),
    pedidos_actuales  integer not null default 0 check (pedidos_actuales >= 0),
    estado            text    not null default 'disponible'
                      check (estado in ('disponible', 'lleno', 'cerrado')),
    created_at        timestamptz not null default now(),
    check (hora_fin > hora_inicio)
);

-- La reservación guarda qué horario ocupó
alter table public.reservaciones
    add column if not exists horario_id bigint
    references public.horarios_disponibles(id) on delete set null;

-- El correo de los usuarios no se puede repetir (RF-02)
create unique index if not exists usuarios_email_unico on public.usuarios (lower(email));

-- Horarios de ejemplo para las próximas fechas (puedes borrarlos desde el panel)
insert into public.horarios_disponibles (fecha, hora_inicio, hora_fin)
select d::date, t.ini, t.fin
from generate_series(current_date + 3, current_date + 30, interval '1 day') d
cross join (values ('12:00'::time, '16:00'::time), ('17:00'::time, '21:00'::time)) as t(ini, fin)
where extract(isodow from d) in (5, 6, 7)
  and not exists (select 1 from public.horarios_disponibles);
