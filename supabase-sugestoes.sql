-- Integra ABA: sugestões enviadas pelo formulário do app.
-- Só acrescenta (tabela nova). Rodar depois de supabase-admin.sql. Pode rodar de novo sem problema.
-- Cada conta só envia; quem lê e marca como vista é o administrador.

create table if not exists public.suggestions (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  at timestamptz not null default now(),
  kind text not null check (kind in ('melhorar', 'novo', 'dificil')),
  msg text not null check (length(btrim(msg)) between 5 and 1000),
  app_ver int,
  device text check (length(device) <= 120),
  done_at timestamptz
);
create index if not exists suggestions_user_at on public.suggestions (user_id, at desc);
alter table public.suggestions enable row level security;

-- conta, data e situação são sempre definidas aqui, nunca pelo app
revoke all on public.suggestions from public, anon, authenticated;
grant insert (kind, msg, app_ver, device) on public.suggestions to authenticated;
grant select, update (done_at) on public.suggestions to authenticated;

drop policy if exists "sugestoes: envia a sua" on public.suggestions;
drop policy if exists "sugestoes: admin le" on public.suggestions;
drop policy if exists "sugestoes: admin marca" on public.suggestions;
create policy "sugestoes: envia a sua" on public.suggestions for insert to authenticated with check (user_id = (select auth.uid()));
create policy "sugestoes: admin le" on public.suggestions for select to authenticated using ((select public.is_admin()));
create policy "sugestoes: admin marca" on public.suggestions for update to authenticated using ((select public.is_admin())) with check ((select public.is_admin()));

-- só conta com e-mail confirmado, no máximo 5 sugestões em 24 horas
create or replace function private.suggestion_guard() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  new.user_id := auth.uid(); new.at := now(); new.done_at := null;
  if not exists (select 1 from auth.users u where u.id = new.user_id and u.email_confirmed_at is not null) then
    raise exception 'conta_sem_confirmacao';
  end if;
  perform pg_advisory_xact_lock(7202, hashtext(new.user_id::text));
  if (select count(*) from public.suggestions s where s.user_id = new.user_id and s.at > now() - interval '1 day') >= 5 then
    raise exception 'limite_sugestoes';
  end if;
  return new;
end $$;
revoke all on function private.suggestion_guard() from public, anon, authenticated;
drop trigger if exists suggestion_guard on public.suggestions;
create trigger suggestion_guard before insert on public.suggestions for each row execute function private.suggestion_guard();
