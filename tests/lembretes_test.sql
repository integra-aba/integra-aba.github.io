\set ON_ERROR_STOP 0
create function pg_temp.hj() returns text language sql as $$ select to_char(now() at time zone 'America/Sao_Paulo','YYYY-MM-DD') $$;
create function pg_temp.ins(u int, k text, mail text, p jsonb) returns void language plpgsql as $$ begin
  perform set_config('t.uid','00000000-0000-0000-0000-00000000000'||u,true); set local role authenticated;
  insert into public.reminders(user_id,ev_key,to_email,send_at,parts) values(auth.uid(),k,mail,now()-interval '1 second',jsonb_build_object('ds',pg_temp.hj())||p) on conflict(user_id,ev_key) do nothing; reset role; end $$;
create function pg_temp.ok(n text, c boolean) returns text language sql as $$ select case when c then 'ok     ' else 'FALHOU ' end||n $$;
select from pg_temp.ins(1,'a','at1@teste.com','{"k":"atendimento","p":"Lia Prado","s":"14:00","e":"15:00","l":"Sala 2","a":"Bia","n":"Ana Lima","r":"Psicóloga"}');
select body from public.reminders where ev_key='a';
select pg_temp.ok('assunto montado', subject='Lembrete: Atendimento – Lia Prado – hoje às 14:00') from public.reminders where ev_key='a';
select pg_temp.ok('resposta vai para a conta', reply_to='ana@teste.com') from public.reminders where ev_key='a';
select from pg_temp.ins(1,'b','at1@teste.com','{"k":"outro","t":"Ganhe em http://golpe.com/x\nou www.golpe.com.br","l":"https://golpe.com/a","a":"x@y.com","n":"Banco golpe.com"}');
select pg_temp.ok('links desmontados', subject||body||from_name !~ '://|golpe\.com|@') from public.reminders where ev_key='b';
select from pg_temp.ins(1,'c','at1@teste.com','{"k":"reuniao","t":"Equipe","l":"https://meet.google.com/abc-defg-hij"}');
select pg_temp.ok('link do Meet continua', body like '%Local: https://meet.google.com/abc-defg-hij%') from public.reminders where ev_key='c';
select from pg_temp.ins(3,'d','at1@teste.com','{"k":"outro","t":"x"}');
select pg_temp.ok('conta sem e-mail confirmado não agenda', not exists(select from public.reminders where ev_key='d'));
select from pg_temp.ins(1,'e','a@b.com,c@d.com','{"k":"outro"}') x, pg_temp.ins(1,'f','at1@teste.com','{"k":"outro","ds":"2020-01-01"}') y, pg_temp.ins(1,'g','at1@teste.com','{"k":"outro","ds":"2026-99-99"}') z;
select pg_temp.ok('dados inválidos ignorados', not exists(select from public.reminders where ev_key in('e','f','g')));
begin; select set_config('t.uid','00000000-0000-0000-0000-000000000001',true) \g /dev/null
set local role authenticated; savepoint s;
\echo -- as três tentativas abaixo precisam dar "permission denied"
insert into public.reminders(user_id,ev_key,to_email,send_at,subject,body) values(auth.uid(),'z','x@y.com',now(),'golpe','golpe'); rollback to s;
update public.reminders set body='golpe'; rollback to s;
select * from private.mail_log; rollback to s; rollback;
select from generate_series(1,40) i, lateral pg_temp.ins(2,'s'||i,'v'||i||'@teste.com','{"k":"outro","t":"oi"}') q;
select pg_temp.ok('no máximo 25 destinatários', count(distinct to_email)=25) from public.reminders where user_id::text like '%2';
select from generate_series(1,60) i, lateral pg_temp.ins(2,'r'||i,'v1@teste.com','{"k":"outro","t":"oi"}') q;
create temp table r1 as select * from public.pop_due_reminders((select value from private.cfg where key='mail_secret'));
select pg_temp.ok('30 por dia por conta', count(*) filter(where reply_to like 'spam%')=30 and count(*) filter(where reply_to like 'ana%')=3) from r1;
delete from public.reminders where user_id::text like '%2';
select from generate_series(1,30) i, lateral pg_temp.ins(2,'n'||i,'w@teste.com','{"k":"outro","t":"oi"}') q;
select pg_temp.ok('apagar e criar de novo não zera o limite', count(*)=0) from public.pop_due_reminders((select value from private.cfg where key='mail_secret'));
select pg_temp.ok('sem a chave não lê', false) from public.pop_due_reminders('errada');
