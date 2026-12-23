#!/bin/sh
# Testa supabase-sugestoes.sql num Postgres local e descartável (nada vai para a nuvem).
cd "$(dirname "$0")/.."; B=$(ls -d /usr/lib/postgresql/*/bin | tail -1); D=$(mktemp -d); chmod 777 "$D"
run(){ if [ "$(id -u)" = 0 ]; then su postgres -c "$1"; else sh -c "$1"; fi; }
run "$B/initdb -D $D/pg -U postgres -A trust -E UTF8 --locale=C.UTF-8 >/dev/null && $B/pg_ctl -D $D/pg -o '-p 5498 -k $D' -l $D/log -w start >/dev/null"
P="psql -h $D -p 5498 -U postgres -v ON_ERROR_STOP=1 -qAt"
$P <<'SQL' >/dev/null
create schema auth; create schema private; create role anon; create role authenticated;
-- como no Supabase: tabela nova nasce liberada, e o script precisa fechar
alter default privileges in schema public grant all on tables to anon, authenticated;
create table auth.users(id uuid primary key, email text, email_confirmed_at timestamptz);
create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('t.uid',true),'')::uuid $$;
create function public.is_admin() returns boolean language sql stable as $$ select coalesce(current_setting('t.uid',true),'') like '%9' $$;
grant usage on schema auth to anon, authenticated;
insert into auth.users select ('00000000-0000-0000-0000-00000000000'||n)::uuid,'u'||n||'@teste.com',case when n<>3 then now() end from unnest(array[1,2,3,9]) n;
SQL
$P -f supabase-sugestoes.sql >/dev/null && $P -f supabase-sugestoes.sql >/dev/null && $P -f tests/sugestoes_test.sql > "$D/out" 2>&1; r=$?
cat "$D/out"; run "$B/pg_ctl -D $D/pg -m immediate stop >/dev/null"
grep -q FALHOU "$D/out" && r=1; rm -rf "$D"; exit $r
