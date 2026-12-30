"""Testa feriados, filtros, Remarcar e mudar só um dia de um compromisso que se repete.
Uso: python3 -m http.server 8765 (na raiz) e python3 tests/agenda_test.py [celular|tablet|pc]"""
import asyncio,datetime as dt,os,sys
from playwright.async_api import async_playwright
from android_test import LAY
U=os.environ.get('SWEEP_URL','http://localhost:8765/index.html');OUT='/tmp/agenda';os.makedirs(OUT,exist_ok=True)
VPS=[('celular',360,740,True),('tablet',820,1180,True),('pc',1280,800,False)]
SEED=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'seed.js'),encoding='utf-8').read()
# calendário oficial de 2026 (Portaria MGI 11.460/2025), mais Páscoas conhecidas de outros anos
F26={'2026-01-01','2026-04-03','2026-04-21','2026-05-01','2026-09-07','2026-10-12','2026-11-02','2026-11-15','2026-11-20','2026-12-25'};P26={'2026-02-16','2026-02-17','2026-06-04'}
async def run(b,name,w,h,touch):
    bad=[];n=0;errs=[]
    def ok(t,c,x=''):
        nonlocal n;n+=1
        if not c:bad.append(f'{t} {str(x)[:300]}')
    c=await b.new_context(viewport={'width':w,'height':h},has_touch=touch,is_mobile=touch,locale='pt-BR',timezone_id='America/Sao_Paulo')
    await c.add_init_script("localStorage.setItem('iaba_tips','off');localStorage.setItem('iaba_test','1');localStorage.setItem('iaba_welcomed','1');localStorage.setItem('iaba_tour','done');localStorage.setItem('iaba_seenver','999')")
    p=await c.new_page();p.set_default_timeout(6000);p.on('pageerror',lambda e:errs.append(str(e)[:200]));J=p.evaluate
    await p.goto(U);await p.wait_for_timeout(900)
    tit=lambda:J("(document.querySelector('#modal.on h2')?.firstChild?.textContent||'').trim()")
    toast=lambda:J("[...document.querySelectorAll('.toast')].pop()?.textContent||''")
    btn=lambda t:p.locator('#modal .acts button',has_text=t)
    async def shot(k):
        await J("$('#toasts').innerHTML=''")
        for dk in (False,True):
            await J(f"setTheme({{id:'{'escuro' if dk else 'puzzle'}',ac:'',dark:null}})");await p.wait_for_timeout(200);l=await J(LAY);ok(f'{k} cabe na tela',not l,l);await p.screenshot(path=f"{OUT}/{name}_{k}_{'escuro' if dk else 'claro'}.png")
        await J("setTheme({id:'puzzle',ac:'',dark:null})")
    # ---- feriados
    H=await J("(()=>{const o={};for(let y=2020;y<=2040;y++)for(let d=y+'-01-01';d<=y+'-12-31';d=addDays(d,1)){const h=holOf(d);if(h)o[d]=h.f?2:1}return o})()")
    ok('feriados de 2026',{k for k,v in H.items() if k[:4]=='2026' and v==1}==F26);ok('pontos facultativos de 2026',{k for k,v in H.items() if k[:4]=='2026' and v==2}==P26)
    for d in('2024-03-29','2025-04-18','2027-03-26','2028-04-14','2038-04-23'):ok('Paixão de Cristo '+d,H.get(d)==1)
    ok('Consciência Negra só desde 2024','2023-11-20' not in H and '2024-11-20' in H);ok('Carnaval e Corpus Christi de 2027',H.get('2027-02-09')==2 and H.get('2027-05-27')==2)
    await J("localStorage.setItem('iaba_agmode','mes');AG={y:2026,m:11,sel:'2026-12-25'};go('agenda');render()")
    ok('conta nova: Natal no mês',await J("document.querySelector('[data-d=\"2026-12-25\"]').matches('.hol')"));ok('conta nova: dia escolhido diz o feriado',await J("$('#dayH').textContent")=='Feriado nacional: Natal')
    if name!='celular':ok('nome no quadro do mês',await p.locator('[data-d="2026-12-25"] .hl').is_visible())
    await shot('mes_vazio')
    await J(SEED);T=await J('todayS()');D=lambda k:(dt.date.fromisoformat(T)+dt.timedelta(k)).isoformat();BR=lambda s:'/'.join(reversed(s.split('-')))
    await J("AG={y:2026,m:1,sel:'2026-02-17'};render()");await shot('mes')
    for m in('semana','dia'):
        await J(f"localStorage.setItem('iaba_agmode','{m}');AG.sel='2026-04-21';render()");ok(f'{m}: Tiradentes no cabeçalho','Tiradentes' in await J("document.querySelector('.wkh').textContent"));await shot(m)
    # ---- série de teste: toda semana desde 3 semanas atrás, com presenças
    async def serie(st=None):
        await J("([d,t,st])=>{all('event').forEach(e=>S.items.delete(e.id));all('superv').forEach(s=>S.items.delete(s.id));put({id:'S',type:'event',kind:'atendimento',patient:'sp0',title:'Atendimento – Lucas Prado',date:d,start:'09:00',end:'10:00',rep:'weekly',until:'',place:'Sala 1',remind:'30',ats:['at1'],people:'',notes:'',st,gid:'g1',gx:[]});go('agenda');render()}",[D(-21),T,st or {D(-21):'realizado',D(-14):'falta',D(-7):'realizado'}])
    occ=lambda k:J("d=>itemsOn(d).filter(o=>o.k==='ev').map(o=>({id:o.it.id,s:o.it.start,p:o.it.place,r:o.it.rep,st:(o.it.st||{})[d]||'',gid:o.it.gid||''}))",D(k))
    abre=lambda k:J("d=>eventModal(get('S'),{occ:d},()=>render())",D(k))
    async def edita(k,**f):
        await abre(k)
        for q,v in f.items():
            e=p.locator(f'#modal [name={q}]');await (e.select_option(v) if q=='rep' else e.fill(v))
        await btn('Salvar').last.click()
    await serie();await abre(7);ok('abre no dia tocado',await J("$('#modal [name=date]').value")==D(7));ok('avisa que repete','Dia '+BR(D(7)) in await J("$('#modal .evw').textContent"));await shot('editar')
    await btn('Salvar').last.click();ok('salvar sem mudar não pergunta',await tit()=='' and len(await J("all('event')"))==1);ok('salvar sem mudar mantém o início',await J("get('S').date")==D(-21))
    await edita(7,place='Sala 9',start='11:00',end='12:00');ok('pergunta o alcance',await tit()=='O que você quer mudar?',await tit());ok('três opções',await p.locator('[data-how]').count()==3);await shot('alcance')
    ok('nada gravado antes de escolher',await J("get('S').place")=='Sala 1');await btn('Voltar').click();ok('voltar mantém o que foi digitado',await J("$('#modal [name=place]').value")=='Sala 9');await btn('Salvar').last.click()
    await p.click('[data-how=um]');a=await occ(7);ok('só um dia mudou',len(a)==1 and a[0]['s']=='11:00' and a[0]['p']=='Sala 9' and a[0]['r']=='none' and not a[0]['gid'],a);a=await occ(14);ok('os outros dias ficam',len(a)==1 and a[0]['id']=='S' and a[0]['p']=='Sala 1',a)
    ics=await J("icsFor([{it:get('S')}]).text()");ok('exportação sem o dia trocado','EXDATE;TZID=America/Sao_Paulo:'+D(7).replace('-','')+'T090000' in ics,ics)
    # este e os próximos
    await serie();await edita(0,start='15:00',end='16:00');await p.click('[data-how=prox]');a,b_=await occ(0),await occ(-7);ok('próximos mudam',a[0]['s']=='15:00' and (await occ(28))[0]['s']=='15:00',a);ok('passado e presença ficam',b_[0]['s']=='09:00' and b_[0]['st']=='realizado',b_);ok('sem endereço do Google repetido',not a[0]['gid'])
    # todos
    await serie();await edita(7,place='Sala 5');await p.click('[data-how=todos]');ok('todos mudam',[(await occ(k))[0]['p'] for k in(-21,0,35)]==['Sala 5']*3);ok('presenças continuam',[(await occ(k))[0]['st'] for k in(-21,-14,-7)]==['realizado','falta','realizado'])
    # mudar de dia da semana não pode mexer no histórico
    await serie();await edita(7,date=D(8));ok('troca de dia não oferece todos',await p.locator('[data-how=todos]').count()==0 and await p.locator('[data-how]').count()==2);await p.click('[data-how=prox]');ok('dia novo daqui para a frente',len(await occ(7))==0 and len(await occ(8))==1 and len(await occ(15))==1 and len(await occ(-7))==1)
    await serie();await edita(-14,rep='biweekly');ok('repetição que perderia presença é barrada',await p.locator('[data-how]').count()==0,await J("$('#modal').innerText"));await btn('Voltar').click();await J('closeModal()')
    await serie();await edita(7,rep='none');ok('mudar a repetição não oferece só um dia',await p.locator('[data-how=um]').count()==0);await p.click('[data-how=prox]');ok('repetição termina no dia escolhido',len(await occ(7))==1 and len(await occ(14))==0 and len(await occ(0))==1)
    await serie();await J("put({id:'V',type:'superv',patient:'sp0',date:todayS(),ev:'S',prog:'<p>x</p>'})");await edita(0,place='Sala 7');await p.click('[data-how=um]');ok('registro de supervisão acompanha',await J("get('V').ev===itemsOn(todayS()).find(o=>o.k==='ev').it.id"))
    # aberto pela busca, sem dia
    await serie();await J("eventModal(get('S'),{},()=>render())");ok('pela busca abre no próximo dia',await J("$('#modal [name=date]').value")==T);await J('closeModal()')
    # ---- remarcar
    await serie();await abre(7);await p.click('#evRe');ok('abre Remarcar',await tit()=='Remarcar');await shot('remarcar');await btn('Remarcar').click();ok('pede mudança',await tit()=='Remarcar' and 'outro' in await toast())
    await p.fill('#modal [name=date]',D(9));await p.fill('#modal [name=start]','13:00');await p.locator('#modal [name=start]').blur();ok('fim acompanha o início',await J("$('#modal [name=end]').value")=='14:00');await btn('Remarcar').click();a=await occ(9);ok('remarcou só o dia',await tit()=='' and len(a)==1 and a[0]['s']=='13:00' and len(await occ(7))==0 and len(await occ(14))==1,a)
    # falta: o original fica
    await serie();await abre(-14);await p.click('#evRe');ok('falta: explica que o dia fica','continua marcado como Falta' in await J("$('#reK').textContent"));ok('falta: sem escolha de alcance',await p.locator('#modal [name=how]').count()==0);await shot('remarcar_falta')
    await p.fill('#modal [name=date]',D(2));await btn('Remarcar').click();a,b_=await occ(-14),await occ(2);ok('falta continua no histórico',a and a[0]['st']=='falta',a);ok('nova data entra sem marcação',len(b_)==1 and b_[0]['st']=='' and b_[0]['r']=='none',b_)
    # presença já marcada não vai para o futuro
    await serie({T:'realizado'});await J("remarcar(get('S'),todayS(),()=>render())");await p.fill('#modal [name=date]',D(3));await btn('Remarcar').click();ok('realizado fica no dia certo',(await occ(0))[0]['st']=='realizado' and (await occ(3))[0]['st']=='')
    # remarcar este e os próximos + conflito
    await serie();await J("d=>put({id:'X',type:'event',kind:'atendimento',patient:'sp0',title:'Outro',date:d,start:'09:30',end:'10:30',rep:'none'})",D(8));await J("d=>remarcar(get('S'),d,()=>render())",D(7));await p.fill('#modal [name=date]',D(8));await p.check('#modal [name=how][value=prox]');await btn('Remarcar').click();ok('avisa conflito',await tit()=='Conflito de agenda',await tit());ok('nada gravado antes de confirmar',len(await occ(7))==1)
    await btn('Voltar').click();ok('voltar guarda a escolha',await J("$('#modal [name=how][value=prox]').checked&&$('#modal [name=date]').value")==D(8));await btn('Remarcar').click();await btn('Remarcar mesmo assim').click();ok('próximos mudaram de dia',len(await occ(15))==1 and len(await occ(14))==0 and (await occ(-7))[0]['st']=='realizado')
    # compromisso simples
    await J("d=>{all('event').forEach(e=>S.items.delete(e.id));put({id:'U',type:'event',kind:'reuniao',title:'Reunião',date:d,start:'08:00',end:'09:30',rep:'none',remind:''});render()}",D(1))
    await J("eventModal(get('U'),{occ:get('U').date},()=>render())");await p.fill('#modal [name=title]','Reunião nova');await btn('Salvar').last.click();ok('simples salva sem perguntar',await tit()=='' and await J("get('U').title")=='Reunião nova' and len(await J("all('event')"))==1)
    await J("eventModal(null,{date:'2026-12-25'},()=>render())");ok('aviso de feriado ao marcar',await J("$('#modal .hlp').textContent")=='Feriado nacional: Natal.');await p.fill('#modal [name=title]','Nova');await btn('Salvar').last.click();ok('criar continua igual',await J("all('event').length")==2)
    await J("get('U').st={};get('U').kind='atendimento';get('U').date=todayS();get('U').st[todayS()]='falta';put(get('U'));lsS('iaba_agmode','mes');AG={y:+todayS().slice(0,4),m:+todayS().slice(5,7)-1,sel:todayS()};go('agenda');render()");await p.locator('.pres').first.click();await btn('Remarcar').click();ok('Remarcar a partir da falta',await tit()=='Remarcar');await J('closeModal()')
    if not touch:
        await p.locator('.evrow .t',has_text='Reunião nova').click(button='right');await p.wait_for_timeout(100);await p.click('#ctxm [data-ca=re]');ok('Remarcar no botão direito',await tit()=='Remarcar');await J('closeModal()')
    # ---- feriados da cidade e do estado
    HT=lambda d:J("d=>{const h=holOf(d);return h?holTxt(h):''}",d)
    async def novo(nome,data,ano=True,salva=True):
        await J("go('config');render()");await p.click('#hlN');await p.fill('#modal [name=n]',nome);await p.fill('#modal [name=date]',data)
        if not ano:await p.uncheck('#modal [name=ano]')
        if salva:await btn('Salvar').click()
    await J("go('config');render()");ok('cartão em Ajustes',await p.locator('#hlN').is_visible() and await p.locator('[data-hol]').count()==0)
    await p.click('#hlN');await btn('Salvar').click();ok('pede o nome',await tit()=='Novo feriado' and 'nome' in await toast());await p.fill('#modal [name=n]','X');await btn('Salvar').click();ok('pede a data',await tit()=='Novo feriado' and 'data' in await toast());await J('closeModal()')
    await novo('Aniversário de Uberlândia','2026-08-31');ok('salvou',await tit()=='' and await p.locator('[data-hol]').inner_text()=='31/08 · Aniversário de Uberlândia')
    ok('repete todo ano',[await HT(d) for d in('2025-08-31','2026-08-31','2030-08-31')]==['Feriado local: Aniversário de Uberlândia']*3 and await HT('2026-08-30')=='')
    await novo('Festa do padroeiro da cidade com um nome bem comprido mesmo','2026-05-18',ano=False);ok('só uma vez',await HT('2026-05-18')!='' and await HT('2027-05-18')=='');ok('em ordem de data',(await p.locator('[data-hol]').first.inner_text()).startswith('18/05/2026'))
    await novo('Natal da cidade','2026-12-25');ok('não repete o nacional',await tit()=='Novo feriado' and 'Natal' in await toast());await J('closeModal()')
    await novo('Outro','2027-08-31');ok('não duplica',await tit()=='Novo feriado' and 'Uberlândia' in await toast());await J('closeModal()')
    await novo('Corpus Christi','2026-06-04',ano=False);ok('vale mais que o ponto facultativo',await HT('2026-06-04')=='Feriado local: Corpus Christi' and (await HT('2027-05-27')).startswith('Ponto'))
    await novo('<img src=x onerror=alert(1)>','2026-07-09');ok('texto não vira código',await p.locator('#main img[src=x]').count()==0)
    await J("$('#hlN').scrollIntoView({block:'center'})");await shot('feriados_ajustes');await p.click('#hlN');await shot('feriado_novo');await J('closeModal()')
    await J("lsS('iaba_agmode','mes');AG={y:2026,m:7,sel:'2026-08-31'};go('agenda');render()");ok('aparece no mês',await J("document.querySelector('[data-d=\"2026-08-31\"]').matches('.hol')") and await J("$('#dayH').textContent")=='Feriado local: Aniversário de Uberlândia');await shot('feriado_mes')
    for m in('semana','dia'):
        await J(f"lsS('iaba_agmode','{m}');AG.sel='2026-08-31';render()");ok(m+': feriado local no cabeçalho','Uberlândia' in await J("document.querySelector('.wkh').textContent"));await shot('feriado_'+m)
    await J("lsS('iaba_agmode','mes');eventModal(null,{date:'2026-08-31'},()=>render())");ok('aviso ao marcar',await J("$('#modal .hlp').textContent")=='Feriado local: Aniversário de Uberlândia.');await J('closeModal()')
    await J("go('config');render()");await p.locator('[data-hol]',has_text='Uberlândia').click();ok('editar abre preenchido',await tit()=='Editar feriado' and await J("$('#modal [name=date]').value")=='2026-08-31');await p.fill('#modal [name=n]','Aniversário');await btn('Salvar').click();ok('editou sem duplicar',await HT('2026-08-31')=='Feriado local: Aniversário' and await J("all('feriado').length")==4)
    await p.locator('[data-hol]',has_text='Aniversário').click();await btn('Excluir').click();ok('excluiu',await HT('2026-08-31')=='' and await p.locator('[data-hol]').count()==3)
    await p.click('#trB');ok('lixeira mostra o feriado','Aniversário' in await J("$('#modal').innerText") and 'Feriado ·' in await J("$('#modal').innerText"));await p.locator('#modal .li',has_text='Aniversário').locator('[data-res]').click();ok('restaurou',await HT('2026-08-31')!='');await J('closeModal()')
    await J("put({id:'HJ',type:'feriado',title:'Dia da cidade',date:todayS(),ano:true});go('inicio');render()");ok('aparece no Início','Dia da cidade' in await J("$('#main').innerText") or await J("!!(HOLC[todayS().slice(0,4)]||{})[todayS()]"))
    ok('vai na cópia de segurança',await J("buildBackup(false).then(f=>f.text()).then(t=>t.includes('Dia da cidade'))"))
    # ---- filtros por tipo e por paciente
    await J("document.querySelectorAll('.toast').forEach(t=>t.remove());all('event').forEach(e=>S.items.delete(e.id));all('task').forEach(e=>S.items.delete(e.id));S.items.delete('HJ');const t=todayS();[['A','atendimento','sp0'],['B','atendimento','sp1'],['C','reuniao',''],['D','supervisao','sp0']].forEach(([id,kind,patient],i)=>put({id,type:'event',kind,patient,title:'Item '+id,date:t,start:'0'+(6+i)+':00',end:'0'+(6+i)+':50',rep:'none'}));put({id:'E',type:'event',kind:'antigo',patient:'',title:'Item E',date:t,allday:true,rep:'none'});put({id:'T',type:'task',title:'Item T',due:t,area:'clinica',prio:'media',done:false});get('sp4').ativo=false;put({id:'spx',type:'patient',nome:'<b>Zé</b> & \"Cia\"',ativo:true})")
    vis=lambda:J("[...new Set([...document.querySelectorAll('#dayL .evrow .t,.wkev,.wkchip')].map(e=>e.dataset.oid||e.textContent.slice(-1)))].sort().join('')")
    fil=lambda q,v:p.select_option('#agF'+q,v)
    for m_ in('mes','semana','dia'):
        await J(f"go('inicio');render();lsS('iaba_agmode','{m_}');AG={{y:+todayS().slice(0,4),m:+todayS().slice(5,7)-1,sel:todayS()}};go('agenda');render()");ok(m_+': sem filtro mostra tudo',await vis()=='ABCDET' and await p.locator('#agFx').count()==0,await vis())
        for k_,p_,q_ in(('atendimento','','AB'),('','sp0','AD'),('atendimento','sp0','A'),('task','','T'),('outro','','E'),('reuniao','sp0',''),('','sp3','')):
            await fil('k',k_);await fil('p',p_);ok(f'{m_}: filtro {k_} {p_}',await vis()==q_,await vis());ok(f'{m_}: contagem {k_} {p_}',(await J("$('#agFn').textContent")).startswith(f'Mostrando {len(q_)} de 6 '),await J("$('#agFn').textContent"))
        if m_=='mes':ok('dia com itens escondidos não aparece como livre','Dia livre' not in await J("$('#dayL').innerText") and '6 itens escondidos' in await J("$('#dayX').textContent"))
        await fil('k','atendimento');await fil('p','sp3');await J("get('sp3').nome='Maria Eduarda dos Santos Oliveira Ferreira';render()");await shot('filtro_'+m_)
        await fil('p','sp0');await J('render()');ok(m_+': filtro continua ao atualizar a tela',await vis()=='A');await p.click('#agN');await p.click('#agP');ok(m_+': filtro continua ao trocar de data',await J('AGF.k+AGF.p')=='atendimentosp0')
        await p.click('#agFx');ok(m_+': mostrar tudo',await vis()=='ABCDET',await vis())
    ok('inativo separado e texto não vira código',await J("$('#agFp optgroup').textContent")=='Davi Martins' and await J("[...$('#agFp').options].some(o=>o.textContent==='<b>Zé</b> & \"Cia\"')"))
    await fil('k','supervisao');await fil('p','sp0');await p.click('#agNew');ok('novo já vem com o filtro',await J("$('#modal [name=kind]').value+$('#evPat').value")=='supervisaoLucas Prado',await J("$('#modal [name=kind]').value+$('#evPat').value"))
    await p.fill('#modal [name=start]','20:00');await p.fill('#modal [name=end]','21:00');await btn('Salvar').last.click();ok('salvou dentro do filtro',await J('AGF.k+AGF.p')=='supervisaosp0' and await J("document.querySelectorAll('.wkev').length")==2,await vis())
    await p.click('#agNew');await p.select_option('#modal [name=kind]','reuniao');await p.fill('#modal [name=title]','Fora');await p.fill('#modal [name=start]','21:00');await p.fill('#modal [name=end]','22:00');await btn('Salvar').last.click();ok('novo fora do filtro aparece',await J("AGF.k+AGF.p")=='' and await J("[...document.querySelectorAll('.wkev')].some(e=>e.textContent.includes('Fora'))") and await J("[...document.querySelectorAll('.toast')].some(t=>t.textContent.includes('filtro'))"))
    await fil('p','sp1');await J("go('inicio');render();go('agenda');render()");ok('sair da Agenda desliga o filtro',await J("AGF.k+AGF.p")=='' and await p.locator('#agFx').count()==0)
    await fil('p','sp1');await J("del('sp1');render()");ok('paciente excluído desliga o filtro',await J('AGF.p')=='' and await p.locator('#agFx').count()==0)
    await fil('k','task');await J("lsS('iaba_agmode','mes');render()");await p.click('#dNew');ok('filtro de tarefa não muda o compromisso novo',await J("$('#modal [name=kind]').value")=='reuniao');await J('closeModal()')
    await J("all('event').forEach(e=>S.items.delete(e.id));put({id:'U',type:'event',kind:'atendimento',title:'Reunião nova',date:todayS(),start:'08:00',end:'09:30',rep:'none',st:{[todayS()]:'falta'}})")
    # fica guardado depois de recarregar
    await p.wait_for_timeout(300);await p.reload();await p.wait_for_timeout(900);ok('feriado continua ao reabrir',await HT('2026-08-31')=='Feriado local: Aniversário');ok('continua salvo ao reabrir',await J("(get('U')||{}).title==='Reunião nova'&&get('U').st[todayS()]==='falta'"),await J("get('U')"))
    await c.close();ok('sem erro de programação',not errs,errs[:4]);return name,n,bad
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(**({'executable_path':'/usr/bin/google-chrome'} if os.path.exists('/usr/bin/google-chrome') else {}),args=['--no-sandbox']);f=0
        for r in await asyncio.gather(*[run(b,*v) for v in VPS if not sys.argv[1:] or v[0] in sys.argv[1:]],return_exceptions=True):
            if isinstance(r,Exception):print('EXC',str(r)[:900]);f=1;continue
            print(f'{r[0]}: {r[1]-len(r[2])}/{r[1]}');[print('  -',x) for x in r[2]];f|=bool(r[2])
        await b.close();sys.exit(f)
if __name__=='__main__':asyncio.run(main())
