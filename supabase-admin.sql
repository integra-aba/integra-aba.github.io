-- Integra ABA: painel do administrador (usuários, uso e erros)
-- 1) Troque SEU_EMAIL_AQUI pelo e-mail da sua conta no app (a que vai ver o painel).
-- 2) Cole tudo no SQL Editor do Supabase e clique em Run.

create schema if not exists private;
revoke all on schema private from anon, authenticated;
create table if not exists private.admins (email text primary key);
insert into private.admins (email) values (lower('SEU_EMAIL_AQUI')) on conflict do nothing;

create or replace function public.is_admin() returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from private.admins a where a.email = lower(coalesce(auth.jwt() ->> 'email', '')));
$$;
grant execute on function public.is_admin() to authenticated;

-- perfil de uso de cada conta (o app atualiza sozinho, no máximo 1 vez por hora)
create table if not exists public.profiles (
  user_id uuid primary key default auth.uid() references auth.users(id) on delete cascade,
  email text, nome text, last_seen timestamptz default now(),
  app_ver int, device text, patients int default 0, items int default 0
);
grant select, insert, update on public.profiles to authenticated;
alter table public.profiles enable row level security;
drop policy if exists "perfil: o seu" on public.profiles;
create policy "perfil: o seu" on public.profiles for all to authenticated
  using (user_id = (select auth.uid()) or (select public.is_admin()))
  with check (user_id = (select auth.uid()));

-- erros que acontecem no app (sem dados de pacientes: só a mensagem técnica)
create table if not exists public.app_errors (
  id bigint generated always as identity primary key,
  user_id uuid default auth.uid(),
  at timestamptz not null default now(),
  msg text not null check (length(msg) <= 500),
  stack text check (length(stack) <= 2000),
  route text, app_ver int, device text
);
create index if not exists app_errors_at on public.app_errors (at desc);
grant insert on public.app_errors to anon, authenticated;
grant select, delete on public.app_errors to authenticated;
alter table public.app_errors enable row level security;
drop policy if exists "erros: qualquer um registra" on public.app_errors;
drop policy if exists "erros: admin le" on public.app_errors;
drop policy if exists "erros: admin apaga" on public.app_errors;
create policy "erros: qualquer um registra" on public.app_errors for insert to anon, authenticated with check (true);
create policy "erros: admin le" on public.app_errors for select to authenticated using ((select public.is_admin()));
create policy "erros: admin apaga" on public.app_errors for delete to authenticated using ((select public.is_admin()));

-- números gerais para o painel (só o admin consegue chamar)
create or replace function public.admin_overview() returns json
language plpgsql stable security definer set search_path = '' as $$
declare r json; rp bigint := 0; rs bigint := 0;
begin
  if not public.is_admin() then raise exception 'acesso negado'; end if;
  if to_regclass('public.reminders') is not null then
    execute 'select count(*) from public.reminders where sent_at is null' into rp;
    execute $q$select count(*) from public.reminders where sent_at > now() - interval '7 days'$q$ into rs;
  end if;
  select json_build_object(
    'users', (select count(*) from auth.users),
    'new7', (select count(*) from auth.users where created_at > now() - interval '7 days'),
    'active7', (select count(*) from public.profiles where last_seen > now() - interval '7 days'),
    'active1', (select count(*) from public.profiles where last_seen > now() - interval '1 day'),
    'errors24', (select count(*) from public.app_errors where at > now() - interval '1 day'),
    'errors7', (select count(*) from public.app_errors where at > now() - interval '7 days'),
    'rows', (select count(*) from public.items),
    'db_mb', round(pg_database_size(current_database()) / 1048576.0, 1),
    'files_mb', round(coalesce((select sum((metadata ->> 'size')::bigint) from storage.objects), 0) / 1048576.0, 1),
    'rem_pending', rp,
    'rem_sent7', rs,
    'list', (select coalesce(json_agg(u order by u.last_seen desc nulls last), '[]'::json) from (
       select au.id, au.email, au.created_at, au.last_sign_in_at, p.nome, p.last_seen, p.app_ver, p.device, p.patients, p.items,
              (select count(*) from public.items i where i.user_id = au.id) as rows
       from auth.users au left join public.profiles p on p.user_id = au.id) u)
  ) into r;
  return r;
end $$;
revoke all on function public.admin_overview() from public, anon;
grant execute on function public.admin_overview() to authenticated;
