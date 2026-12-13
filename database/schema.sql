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

-- Los horarios NO se crean aquí: solo existen los que el administrador da de alta en el panel
-- (Horarios → Agregar). Para borrar los de ejemplo de versiones anteriores: limpiar_horarios_ejemplo.sql
