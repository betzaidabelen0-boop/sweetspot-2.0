-- =====================================================================
-- SweetsPot · Cuentas de clientes (registro, verificación por correo y
-- recuperación de contraseña). Ejecutar UNA vez en Supabase → SQL Editor.
-- Es seguro volver a correrlo.
-- Las cuentas del personal (admin / empleado) siguen en public.usuarios.
-- =====================================================================

create table if not exists public.clientes (
    id                   bigint generated always as identity primary key,
    nombre               text        not null,
    email                text        not null,
    telefono             text        not null check (telefono ~ '^[0-9]{10}$'),
    password_hash        text        not null,
    verificado           boolean     not null default false,
    -- Solo se guarda el SHA-256 de los enlaces que se mandan por correo
    verificacion_hash    text,
    verificacion_expira  timestamptz,
    recuperacion_hash    text,
    recuperacion_expira  timestamptz,
    created_at           timestamptz not null default now()
);

-- Un correo = una cuenta (sin importar mayúsculas)
create unique index if not exists clientes_email_unico on public.clientes (lower(email));

-- Cada reservación queda ligada a la cuenta del cliente que la hizo
alter table public.reservaciones
    add column if not exists cliente_id bigint
    references public.clientes(id) on delete set null;

create index if not exists reservaciones_cliente_idx on public.reservaciones (cliente_id);

-- Nota: si ya usas la llave secreta (sb_secret_...) en el .env, activa también RLS:
--   alter table public.clientes enable row level security;
-- Con la llave publicable NO la actives todavía, o el sitio no podrá leer la tabla.
