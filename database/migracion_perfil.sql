-- "Mi perfil": avisos por correo de reservaciones nuevas, nombre para mostrar y foto de perfil.
alter table public.usuarios add column if not exists avisos_correo boolean not null default false;
alter table public.usuarios add column if not exists nombre text;
alter table public.usuarios add column if not exists foto text;
