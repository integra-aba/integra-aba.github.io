"""Testa o tutorial da primeira vez de cada função (TIPS) em celular, tablet e computador.
Uso: python3 -m http.server 8765 (na raiz), python3 tests/make_staging.py e python3 tests/tips_test.py"""
import asyncio,os,sys
from playwright.async_api import async_playwright
U=os.environ.get('TIPS_URL','http://localhost:8765/teste/');OUT='/tmp/tips';os.makedirs(OUT,exist_ok=True)
VPS=[('celular',360,740,True),('deitado',740,360,True),('tablet',820,1180,True),('pc',1280,800,False)]
# como chegar em cada função com os dados de exemplo
P="all('patient')[0]"
OPEN={'remarcar':"remarcar(all('event').find(e=>e.rep==='weekly'),todayS(),()=>{})",'repetido':"(()=>{const e=all('event').find(e=>e.rep==='weekly');evScope(e,todayS(),Object.assign({},e,{date:todayS(),place:'Sala 8'}),()=>{},()=>{})})()",
'compromisso':"go('agenda');render();eventModal(null,{date:todayS(),kind:'atendimento'},()=>{})",'feriado':"go('config');render();holModal(null,()=>{})",'tarefa':"go('tarefas');render();taskModal(null,()=>{})",
'paciente_novo':"go('pacientes');render();patientModal(null,()=>{})",'importar':"go('pacientes');render();importPatients(()=>{})",
'sessao':f"sessionModal({P},()=>{{}})",'programa_novo':f"progModal({P}.id,null,()=>{{}})",'relatorio_novo':f"newReportModal({P}.id)",'evolucao':f"evoReportModal({P})",
'protocolo':"applyProtocol({v:Object.keys(BUILTIN)[0]},()=>{})",
'ats':"go('supervisao');render();atsModal()",'apresentacao_nova':"go('slides');render();newDeckModal()",'busca':"searchModal()",'sugestao':"go('config');render();suggestModal()",
'agenda':"lsS('iaba_agmode','mes');go('agenda');render()",'tarefas':"go('tarefas');render()",'pacientes':"go('pacientes');render()",'pasta':f"PF.tab='ag';go('pacientes',{P}.id);render()",
'evolucao_aba':f"PF.tab='gr';go('pacientes',{P}.id);render()",'frequencia':"go('frequencia');render()",'supervisao':"go('supervisao');render()",'supervisao_reg':"go('supervisao',all('superv')[0].id);render()",
'relatorios':"go('relatorios');render()",'relatorio_editor':"go('relatorios',all('report')[0].id);render()",'graficos':"go('graficos');render()",
'grafico_editor':"go('graficos','chT');render()",'estudar':"go('estudar');render()",'caderno':"go('caderno');render()",'slides':"go('slides');render()",'slides_editor':"go('slides','dkT');render()"}
SETUP="""()=>{const p=all('patient')[0];put({id:'g1',type:'prog',patient:p.id,name:'Mando',reg:'tent',status:'ativo',crit:80,critN:3,alvos:[{id:'a',n:'Água',st:'treino'},{id:'b',n:'Bola',st:'treino'}]});
 const t=JSON.parse(JSON.stringify(Object.values(CTPL)[0]));delete t.n;put(Object.assign({id:'chT',type:'chart',title:'G'},t));
 setTheme({id:'puzzle',ac:'',dark:null})}"""
GEO="""()=>{if(!TIP)return null;const el=$('#tour'),a=el.getBoundingClientRect(),q=TIP.x.s[TIP.i][0],t=$('.tour-hl'),b=t&&t.getBoundingClientRect();
 const ov=b?Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left))*Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top))/(b.width*b.height):0;
 return{k:TIP.x.k,i:TIP.i,n:TIP.x.s.length,q,hl:!!t,ov:Math.round(ov*100),fits:a.left>=0&&a.top>=0&&a.right<=innerWidth+1&&a.bottom<=innerHeight+1,vis:!b||(b.bottom>0&&b.top<innerHeight&&b.right>0&&b.left<innerWidth),pt:b?[b.left+b.width/2,b.top+b.height/2].map(Math.round):0}}"""
async def run(b,name,w,h,touch):
    bad=[];n=0;semalvo=set()
    def ok(c,m):
        nonlocal n;n+=1
        if not c:bad.append(m)
    c=await b.new_context(viewport={'width':w,'height':h},has_touch=touch,is_mobile=touch,locale='pt-BR',timezone_id='America/Sao_Paulo');g=await c.new_page();errs=[];g.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await g.goto(U);await g.wait_for_timeout(1800);await g.evaluate("$('#tstBar')?.remove()");await g.evaluate(SETUP)
    await g.evaluate("()=>{newReportModal(all('patient')[0].id)}");await g.evaluate("()=>{closeModal()}")
    await g.evaluate("()=>{go('slides');render();newDeckModal()}");await g.locator('#modal .acts .p').click();await g.wait_for_timeout(300)
    await g.evaluate("()=>{const d=JSON.parse(JSON.stringify(all('deck')[0]));d.id='dkT';put(d);closeModal();tipEnd()}")
    ks=await g.evaluate("TIPS.map(x=>x.k)");ok(set(ks)==set(OPEN),'faltou caminho: '+str(set(ks)^set(OPEN)))
    for k in ks:
        await g.evaluate("()=>{closeModal();tipEnd();const T={};TIPS.forEach(x=>T[x.k]=1);cfg().tips=T;go('inicio');render()}")
        await g.evaluate("k=>{delete cfg().tips[k]}",k)
        try:await g.evaluate('()=>{'+OPEN[k]+'}')
        except Exception as e:ok(False,f'{k}: não abriu {str(e)[:160]}');continue
        try:await g.wait_for_function('()=>TIP',timeout=2500)
        except Exception:ok(False,f'{k}: tutorial não apareceu');await g.screenshot(path=f'{OUT}/{name}_{k}_X.png');continue
        while True:
            await g.wait_for_timeout(330);s=await g.evaluate(GEO);i=s['i'];tag=f"{k} passo {i+1}"
            ok(s['k']==k,f"{tag}: abriu {s['k']}");ok(s['fits'],tag+': cartão fora da tela');ok(s['vis'],tag+': alvo fora da tela')
            ok(s['ov']<=(45 if h<500 else 20),f"{tag}: cartão cobre {s['ov']}% do alvo {s['q']}")
            if s['q'] and not s['hl']:semalvo.add(f"{k}:{s['q']}")
            await g.screenshot(path=f'{OUT}/{name}_{k}_{i+1}.png')
            await g.click('#tNx',timeout=3000)
            if i+1>=s['n']:break
        ok(not await g.evaluate('()=>!!TIP||!!$("#tour")||!!$(".tour-hl")'),k+': não fechou')
        await g.evaluate('()=>{'+OPEN[k]+'}');await g.wait_for_timeout(900);ok(not await g.evaluate('()=>!!TIP'),k+': apareceu de novo')
        q=g.locator('#modal.on .tipq' if await g.evaluate("()=>!!$('#modal.on')") else '#main .tipq');cnt=await q.count();ok(cnt==1,f'{k}: botão ? = {cnt}')
        if cnt:
            await q.first.click(timeout=3000);ok(await g.evaluate('()=>TIP&&TIP.x.k')==k,k+': botão ? não reabriu');await g.click('#tSk')
    # desligar, religar, fechar janela no meio, recarregar
    await g.evaluate("()=>{closeModal();cfg().tips={};saveCfg();go('tarefas');render()}");await g.wait_for_function('()=>TIP');await g.click('#tOff');await g.evaluate("()=>{go('agenda');render()}");await g.wait_for_timeout(900);ok(not await g.evaluate('()=>!!TIP'),'desligar dicas não valeu')
    await g.wait_for_timeout(600);await g.reload();await g.wait_for_timeout(1500);ok(await g.evaluate('()=>cfg().tips&&cfg().tips.off')==1,'não guardou depois de recarregar')
    await g.evaluate("()=>{go('config');render()}");await g.evaluate("()=>$('#tipAgain').click()");await g.evaluate("()=>{go('agenda');render();}");await g.wait_for_function('()=>TIP');ok(True,'')
    await g.evaluate("()=>{taskModal(null,()=>{})}");await g.wait_for_timeout(1000);ok(await g.evaluate('()=>TIP&&TIP.x.k')=='tarefa','janela aberta no meio');await g.evaluate('()=>closeModal()');await g.wait_for_timeout(900);ok(not await g.evaluate('()=>TIP&&TIP.x.k==="tarefa"'),'dica ficou depois de fechar a janela')
    # conta vazia
    await g.evaluate("()=>{[...S.items.values()].filter(x=>x.id!=='settings').forEach(x=>S.items.delete(x.id));closeModal();tipEnd()}")
    for k in ['agenda','tarefas','pacientes','frequencia','supervisao','relatorios','graficos','estudar','caderno','slides']:
        await g.evaluate("k=>{tipEnd();cfg().tips={};go(k);render()}",k)
        try:await g.wait_for_function('k=>TIP&&TIP.x.k===k',arg=k,timeout=2500)
        except Exception:ok(False,'vazio '+k+': não apareceu');continue
        while await g.evaluate('()=>!!TIP'):
            s=await g.evaluate(GEO);ok(s['fits'] and s['vis'] and s['ov']<=(45 if h<500 else 20),f"vazio {k} {s}");await g.click('#tNx')
    ok(not errs,'erros: '+str(errs[:4]))
    await c.close();return name,n,bad,sorted(semalvo)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**({'executable_path':'/usr/bin/google-chrome'} if os.path.exists('/usr/bin/google-chrome') else {}),args=['--no-sandbox'])
        f=0
        for r in await asyncio.gather(*[run(b,*v) for v in VPS if not sys.argv[1:] or v[0] in sys.argv[1:]],return_exceptions=True):
            if isinstance(r,Exception):print('EXC',str(r)[:600]);f=1;continue
            print(f'{r[0]}: {r[1]-len(r[2])}/{r[1]}');[print('  -',x) for x in r[2]];print('  sem destaque:',r[3]);f|=bool(r[2])
        await b.close();sys.exit(f)
asyncio.run(main())
