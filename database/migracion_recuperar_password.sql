-- SweetsPot · Columnas para recuperar la contraseña por correo.
-- Ejecutar una sola vez en Supabase → SQL Editor (es seguro repetirlo).
alter table public.usuarios
    add column if not exists password_temporal_hash text,
    add column if not exists temporal_expira timestamptz;
