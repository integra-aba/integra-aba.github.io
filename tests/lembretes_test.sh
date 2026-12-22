#!/bin/sh
# Testa supabase-lembretes*.sql num Postgres local e descartável (nada vai para a nuvem).
cd "$(dirname "$0")/.."; B=$(ls -d /usr/lib/postgresql/*/bin | tail -1); D=$(mktemp -d); chmod 777 "$D"
R=""; [ "$(id -u)" = 0 ] && R="su postgres -c"
run(){ if [ -n "$R" ]; then su postgres -c "$1"; else sh -c "$1"; fi; }
run "$B/initdb -D $D/pg -A trust -E UTF8 --locale=C.UTF-8 >/dev/null && $B/pg_ctl -D $D/pg -o '-p 5499 -k $D' -l $D/log -w start >/dev/null"
P="psql -h $D -p 5499 -U postgres -v ON_ERROR_STOP=1 -qAt"
[ -n "$R" ] || P="psql -h $D -p 5499 -d postgres -v ON_ERROR_STOP=1 -qAt"
$P <<'SQL' >/dev/null
create schema auth; create schema extensions; create extension pgcrypto schema extensions;
create role anon; create role authenticated;
create table auth.users(id uuid primary key, email text, email_confirmed_at timestamptz);
create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('t.uid',true),'')::uuid $$;
grant usage on schema auth to anon, authenticated; grant execute on function auth.uid() to anon, authenticated;
insert into auth.users values('00000000-0000-0000-0000-000000000001','ana@teste.com',now()),('00000000-0000-0000-0000-000000000002','spam@teste.com',now()),('00000000-0000-0000-0000-000000000003','nova@teste.com',null);
SQL
$P -f supabase-lembretes.sql >/dev/null; $P -f supabase-lembretes-seguranca.sql >/dev/null && $P -f supabase-lembretes-seguranca.sql >/dev/null
$P -f tests/lembretes_test.sql 2>&1; run "$B/pg_ctl -D $D/pg -m immediate stop >/dev/null"; rm -rf "$D"
