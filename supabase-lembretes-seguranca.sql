-- Integra ABA: lembretes por e-mail com texto montado no servidor e limites por conta.
-- O app manda só os dados do compromisso (coluna parts); assunto e corpo saem daqui.
-- Rodar depois de supabase-lembretes.sql. Pode rodar de novo sem problema.

alter table public.reminders add column if not exists parts jsonb;

-- quantos lembretes cada conta já mandou no dia (fora do alcance do app)
create table if not exists private.mail_log (
  user_id uuid not null references auth.users(id) on delete cascade,
  day date not null,
  n int not null default 0,
  primary key (user_id, day)
);
revoke all on private.mail_log from public, anon, authenticated;

-- texto de uma linha, curto e sem links nem endereços clicáveis
create or replace function private.mail_txt(x text, n int) returns text
language sql immutable set search_path = '' as $$
  select left(btrim(regexp_replace(regexp_replace(regexp_replace(regexp_replace(coalesce(x, ''),
    '[[:cntrl:]]+', ' ', 'g'), '[a-zA-Z]+://', ' ', 'g'), '@', ' ', 'g'),
    '([[:alnum:]_-])\.([[:alnum:]_-])', '\1. \2', 'g')), n);
$$;

create or replace function private.reminder_guard() returns trigger
language plpgsql security definer set search_path = '' as $$
declare p jsonb; d date; s text; e text; k text; what text; quando text; lugar text; mail text;
begin
  -- só conta com e-mail confirmado; o endereço de resposta é sempre o da própria conta
  select u.email into mail from auth.users u where u.id = new.user_id and u.email_confirmed_at is not null;
  if mail is null then return null; end if;
  p := new.parts;
  if p is null or jsonb_typeof(p) <> 'object' then return null; end if;
  if length(new.ev_key) > 200 or new.to_email !~ '^[^@\s,;<>"]{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,}$' then return null; end if;
  if coalesce(p ->> 'ds', '') !~ '^\d{4}-\d{2}-\d{2}$' then return null; end if;
  begin d := (p ->> 'ds')::date; exception when others then return null; end;
  if d < (now() at time zone 'America/Sao_Paulo')::date - 1 or d > (now() at time zone 'America/Sao_Paulo')::date + 40 then return null; end if;
  if new.send_at < now() - interval '1 hour' or new.send_at > now() + interval '41 days' then return null; end if;

  -- limites por conta: 600 na fila e 25 destinatários diferentes
  if (select count(*) from public.reminders r where r.user_id = new.user_id and r.sent_at is null) >= 600 then return null; end if;
  if not exists (select 1 from public.reminders r where r.user_id = new.user_id and lower(r.to_email) = lower(new.to_email))
     and (select count(distinct lower(r.to_email)) from public.reminders r where r.user_id = new.user_id) >= 25 then return null; end if;

  s := case when p ->> 's' ~ '^\d{2}:\d{2}$' then p ->> 's' end;
  e := case when p ->> 'e' ~ '^\d{2}:\d{2}$' then p ->> 'e' end;
  k := case p ->> 'k' when 'reuniao' then 'Reunião' when 'atendimento' then 'Atendimento' when 'supervisao' then 'Supervisão'
       when 'estudo' then 'Estudo' when 'pais' then 'Reunião com pais' when 'pessoal' then 'Pessoal' when 'outro' then 'Outro' else 'Compromisso' end;
  what := case when private.mail_txt(p ->> 'p', 80) <> '' then k || ' – ' || private.mail_txt(p ->> 'p', 80)
               when private.mail_txt(p ->> 't', 80) <> '' then private.mail_txt(p ->> 't', 80) else k end;
  quando := (array['Domingo','Segunda-feira','Terça-feira','Quarta-feira','Quinta-feira','Sexta-feira','Sábado'])[extract(dow from d)::int + 1]
            || ', ' || to_char(d, 'DD/MM/YYYY') || coalesce(' às ' || s, '') || case when s is not null then coalesce(' até ' || e, '') else '' end;
  -- link só de sala de vídeo conhecida
  lugar := case when p ->> 'l' ~ '^https://(meet\.google\.com|([a-z0-9-]+\.)?zoom\.us|teams\.microsoft\.com|teams\.live\.com)/[A-Za-z0-9/_?=&%.:@~-]{1,250}$'
                then p ->> 'l' else private.mail_txt(p ->> 'l', 120) end;

  new.id := gen_random_uuid(); new.created_at := now(); new.sent_at := null; new.reply_to := mail;
  new.from_name := coalesce(nullif(private.mail_txt(p ->> 'n', 60), ''), 'Integra ABA');
  new.subject := 'Lembrete: ' || what || ' – hoje' || coalesce(' às ' || s, '');
  new.body := 'Olá' || coalesce(', ' || nullif(private.mail_txt(p ->> 'a', 40), ''), '') || '!' || E'\n\nLembrete do compromisso de hoje:\n\n'
    || what || E'\n' || quando || case when lugar <> '' then E'\nLocal: ' || lugar else '' end
    || E'\n\nAté lá,\n' || new.from_name || coalesce(E'\n' || nullif(private.mail_txt(p ->> 'r', 60), ''), '')
    || E'\n\nEnviado pelo app Integra ABA. Não quer mais receber? Responda a este e-mail.';
  return new;
end $$;
revoke all on function private.reminder_guard() from public;
drop trigger if exists reminder_guard on public.reminders;
create trigger reminder_guard before insert on public.reminders for each row execute function private.reminder_guard();

-- lembrete agendado não se altera: o app apaga e cria de novo; quem não entrou na conta não mexe na tabela
revoke all on public.reminders from anon, authenticated;
grant select, delete on public.reminders to authenticated;
grant insert (user_id, ev_key, to_email, send_at, parts) on public.reminders to authenticated;

-- o robô leva no máximo 30 por conta por dia e 90 no total do dia (limite do Gmail: 100)
create or replace function public.pop_due_reminders(p_secret text)
returns table (id uuid, to_email text, subject text, body text, from_name text, reply_to text)
language plpgsql security definer set search_path = '' as $$
declare hoje date := (now() at time zone 'America/Sao_Paulo')::date; livre int;
begin
  if p_secret is null or p_secret <> (select c.value from private.cfg c where c.key = 'mail_secret') then
    raise exception 'chave invalida';
  end if;
  perform pg_advisory_xact_lock(7201);
  select greatest(0, 90 - coalesce(sum(m.n), 0))::int into livre from private.mail_log m where m.day = hoje;
  return query
  with fila as (
    select r2.id, r2.user_id, r2.send_at, row_number() over (partition by r2.user_id order by r2.send_at, r2.id) as pos
      from public.reminders r2
     where r2.sent_at is null and r2.parts is not null and r2.send_at <= now() and r2.send_at > now() - interval '1 day'
  ), vai as (
    select f.id, f.user_id from fila f left join private.mail_log m on m.user_id = f.user_id and m.day = hoje
     where f.pos <= 30 - coalesce(m.n, 0) order by f.pos, f.send_at limit least(80, livre)
  ), conta as (
    insert into private.mail_log as ml (user_id, day, n) select v.user_id, hoje, count(*) from vai v group by v.user_id
    on conflict (user_id, day) do update set n = ml.n + excluded.n
  )
  update public.reminders r set sent_at = now() where r.id in (select v.id from vai v)
  returning r.id, r.to_email, r.subject, r.body, r.from_name, r.reply_to;
end $$;
revoke all on function public.pop_due_reminders(text) from public;
grant execute on function public.pop_due_reminders(text) to anon;
