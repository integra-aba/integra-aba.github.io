-- roda um comando como uma conta (0 = sem login) e devolve 'ok:linhas' ou a mensagem do erro
create function public.t(u int, q text) returns text language plpgsql as $$ declare n int; r text; begin
  perform set_config('t.uid',case when u>0 then '00000000-0000-0000-0000-00000000000'||u else '' end,true);
  begin execute 'set local role '||case when u>0 then 'authenticated' else 'anon' end; execute q; get diagnostics n=row_count; r:='ok:'||n;
  exception when others then r:=sqlerrm; end; reset role; return r; end $$;
create function public.ck(n text, r text, want text) returns text language sql as $$ select case when r like want then 'ok     '||n else 'FALHOU '||n||' -> '||r end $$;
\set i '''insert into public.suggestions(kind,msg,app_ver,device) values(''''novo'''',''''Uma ideia de teste'''',94,''''PC'''')'''
select public.ck('envia a sua',public.t(1,:i),'ok:1');
select public.ck('grava a conta certa',(select count(*)::text from public.suggestions where user_id::text like '%1' and done_at is null),'1');
select public.ck('sem login não envia',public.t(0,:i),'permission denied%');
select public.ck('sem login não lê',public.t(0,'select * from public.suggestions'),'permission denied%');
select public.ck('e-mail sem confirmar não envia',public.t(3,:i),'conta_sem_confirmacao');
select public.ck('não envia em nome de outra conta',public.t(1,'insert into public.suggestions(user_id,kind,msg) values(''00000000-0000-0000-0000-000000000002'',''novo'',''texto'')'),'permission denied%');
select public.ck('não escolhe a data',public.t(1,'insert into public.suggestions(at,kind,msg) values(now()-interval ''9 days'',''novo'',''texto'')'),'permission denied%');
select public.ck('tipo inválido',public.t(1,'insert into public.suggestions(kind,msg) values(''x'',''texto bom'')'),'%check constraint%');
select public.ck('texto vazio',public.t(1,'insert into public.suggestions(kind,msg) values(''novo'',''        '')'),'%check constraint%');
select public.ck('texto longo demais',public.t(1,'insert into public.suggestions(kind,msg) values(''novo'',repeat(''a'',1001))'),'%check constraint%');
select public.ck('quem envia não lê',public.t(1,'select * from public.suggestions'),'ok:0');
select public.ck('outra conta não lê',public.t(2,'select * from public.suggestions'),'ok:0');
select public.ck('conta comum não marca',public.t(1,'update public.suggestions set done_at=now()'),'ok:0');
select public.ck('conta comum não apaga',public.t(1,'delete from public.suggestions'),'permission denied%');
select public.ck('da 2ª à 5ª passam',(select string_agg(public.t(1,:i),',') from generate_series(1,4)),'ok:1,ok:1,ok:1,ok:1');
select public.ck('a 6ª no dia é barrada',public.t(1,:i),'limite_sugestoes');
select public.ck('o limite é por conta',public.t(2,:i),'ok:1');
update public.suggestions set at=at-interval '25 hours' where user_id::text like '%1';
select public.ck('no dia seguinte volta',public.t(1,:i),'ok:1');
select public.ck('admin lê tudo',public.t(9,'select * from public.suggestions'),'ok:7');
select public.ck('admin marca como vista',public.t(9,'update public.suggestions set done_at=now() where id=(select min(id) from public.suggestions)'),'ok:1');
select public.ck('admin não altera o texto',public.t(9,'update public.suggestions set msg=''outro texto'''),'permission denied%');
delete from auth.users where id::text like '%1';
select public.ck('excluir a conta leva as sugestões',(select count(*)::text from public.suggestions),'1');
