-- SweetsPot · Historial de cada reservación: quién cambió su estado, cuándo y por qué
-- (también guarda el motivo cuando el cliente cancela). Ejecutar una vez en Supabase → SQL Editor.
create table if not exists public.reservacion_historial (
    id               bigint generated always as identity primary key,
    reservacion_id   bigint      not null references public.reservaciones(id) on delete cascade,
    estado_anterior  text,
    estado_nuevo     text        not null,
    autor            text        not null,
    motivo           text,
    created_at       timestamptz not null default now()
);
create index if not exists reservacion_historial_idx on public.reservacion_historial (reservacion_id);
