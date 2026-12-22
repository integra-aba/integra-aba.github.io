-- Integra ABA: lembretes por e-mail para as ATs
-- Cole tudo no SQL Editor do Supabase e clique em Run.
-- No fim aparece uma CHAVE. Copie e cole no robô do Gmail (passo seguinte).

create table if not exists public.reminders (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  ev_key text not null,
  to_email text not null,
  send_at timestamptz not null,
  subject text not null,
  body text not null,
  from_name text,
  reply_to text,
  sent_at timestamptz,
  created_at timestamptz not null default now(),
  unique (user_id, ev_key)
);
create index if not exists reminders_due on public.reminders (send_at) where sent_at is null;

grant select, insert, update, delete on public.reminders to authenticated;
alter table public.reminders enable row level security;
drop policy if exists "lembretes: so os seus" on public.reminders;
create policy "lembretes: so os seus" on public.reminders for all to authenticated
  using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));

-- chave secreta que só o robô do Gmail conhece
create schema if not exists private;
revoke all on schema private from anon, authenticated;
create table if not exists private.cfg (key text primary key, value text not null);
insert into private.cfg (key, value) values ('mail_secret', encode(extensions.gen_random_bytes(24), 'hex'))
  on conflict (key) do nothing;

-- o robô chama esta função: ela entrega os lembretes vencidos e já marca como enviados
create or replace function public.pop_due_reminders(p_secret text)
returns table (id uuid, to_email text, subject text, body text, from_name text, reply_to text)
language plpgsql security definer set search_path = '' as $$
begin
  if p_secret is null or p_secret <> (select c.value from private.cfg c where c.key = 'mail_secret') then
    raise exception 'chave invalida';
  end if;
  return query
  update public.reminders r set sent_at = now()
   where r.id in (select r2.id from public.reminders r2
                   where r2.sent_at is null and r2.send_at <= now() and r2.send_at > now() - interval '1 day'
                   order by r2.send_at limit 80)
  returning r.id, r.to_email, r.subject, r.body, r.from_name, r.reply_to;
end $$;
revoke all on function public.pop_due_reminders(text) from public;
grant execute on function public.pop_due_reminders(text) to anon;

-- limpa lembretes enviados há mais de 30 dias
create or replace function public.purge_old_reminders(p_secret text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if p_secret <> (select c.value from private.cfg c where c.key = 'mail_secret') then raise exception 'chave invalida'; end if;
  delete from public.reminders where sent_at < now() - interval '30 days' or (sent_at is null and send_at < now() - interval '2 days');
end $$;
revoke all on function public.purge_old_reminders(text) from public;
grant execute on function public.purge_old_reminders(text) to anon;

-- mostra a chave para copiar
select value as chave_do_robo from private.cfg where key = 'mail_secret';
