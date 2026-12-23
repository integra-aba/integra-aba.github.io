"""Testa o formulário de sugestões: com conta, sem conta, limites, nome de paciente e painel do administrador.
Uso: python3 -m http.server 8765 (na raiz) e python3 tests/sugestoes_test.py"""
import asyncio,json,os,sys
from playwright.async_api import async_playwright
from android_test import Cloud,LAY,CORS
U=os.environ.get('SWEEP_URL','http://localhost:8765/index.html');OUT='/tmp/sugestoes';os.makedirs(OUT,exist_ok=True)
VPS=[('celular',360,740,True),('tablet',820,1180,True),('pc',1280,800,False)]
SEED=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'seed.js'),encoding='utf-8').read()
async def run(b,name,w,h,touch):
    bad=[];n=0;errs=[]
    def ok(t,c,x=''):
        nonlocal n;n+=1
        if not c:bad.append(f'{t} {str(x)[:250]}')
    cl=Cloud();sent=[];patch=[];mode={'v':'ok'}
    async def sug(r):
        q=r.request
        async def out(c,j):await r.fulfill(status=c,headers=CORS,content_type='application/json',body=json.dumps(j))
        if q.method=='OPTIONS':return await r.fulfill(status=204,headers=CORS)
        if q.method=='GET':return await out(200,[] if patch else [{'id':7,'user_id':'u1','at':'2026-12-22T12:00:00+00:00','kind':'novo','msg':'<b>Texto</b> de teste\ncom duas linhas','app_ver':94,'device':'PC','done_at':None}])
        if q.method=='PATCH':patch.append((q.url,json.loads(q.post_data)));return await out(200,[])
        if mode['v']=='limite':return await out(400,{'code':'P0001','details':None,'hint':None,'message':'limite_sugestoes'})
        if mode['v']=='erro':return await out(500,{'message':'x'})
        await asyncio.sleep(.2);sent.append(json.loads(q.post_data));await out(201,[])
    async def ctx(conta):
        c=await b.new_context(viewport={'width':w,'height':h},has_touch=touch,is_mobile=touch,locale='pt-BR',timezone_id='America/Sao_Paulo')
        await c.add_init_script("try{localStorage.setItem('iaba_tips','off');localStorage.setItem('iaba_seenver','999');"+("" if conta else "localStorage.setItem('iaba_test','1');")+"}catch(e){}")
        await c.route('https://otpueddkyyxwgteuyxmx.supabase.co/**',cl.sb);await c.route('**/rest/v1/suggestions**',sug)
        p=await c.new_page();p.set_default_timeout(7000);p.on('pageerror',lambda e:errs.append(str(e)[:200]));return c,p
    tit=lambda p:p.evaluate("document.querySelector('#modal.on h2')?.textContent||''")
    msg=lambda p:p.evaluate("(e=>e&&e.style.display!=='none'?e.textContent:'')(document.querySelector('#sgE'))")
    async def shot(p,k):
        for dk in (False,True):
            await p.evaluate(f"setTheme({{id:'{'escuro' if dk else 'puzzle'}',ac:'',dark:null}})");await p.wait_for_timeout(250);l=await p.evaluate(LAY);ok(f'{k} cabe na tela',not l,l);await p.screenshot(path=f"{OUT}/{name}_{k}_{'escuro' if dk else 'claro'}.png")
        await p.evaluate("setTheme({id:'puzzle',ac:'',dark:null})")
    go=lambda p:p.click('#modal .acts .p')
    # ---- sem conta: passa para o suporte com o texto pronto
    c,p=await ctx(False);await p.goto(U);await p.wait_for_timeout(1200);await p.evaluate("()=>{go('config');render()}");await p.locator('#sgB').scroll_into_view_if_needed();await shot(p,'ajustes');await p.click('#sgB');ok('abre pelos Ajustes',(await tit(p)).startswith('Dar uma sugestão'))
    await go(p);ok('vazio pede o texto','Escreva' in await msg(p));await p.fill('#sgT','Queria imprimir a agenda');ok('digitar limpa o aviso',not await msg(p));await go(p)
    ok('sem conta vai para o suporte',await tit(p)=='Falar com o suporte' and await p.input_value('#spD')=='Queria imprimir a agenda');ok('assunto já marcado',await p.evaluate("SUP_PROBS[+$('[name=sp]:checked').value]")=='Sugestão de melhoria')
    ok('mensagem do WhatsApp pronta','Queria%20imprimir' in await p.get_attribute('#spW','href'));ok('sem conta não oferece envio pelo app',not await p.is_visible('#spS'));await p.evaluate("()=>{closeModal();supportModal()}");ok('suporte comum começa no primeiro assunto',await p.evaluate("$('[name=sp]:checked').value")=='0' and await p.input_value('#spD')=='');await c.close();ok('sem conta nada foi enviado',not sent)
    # ---- com conta
    c,p=await ctx(True);cl.users['ana@teste.com']='senha123';await p.goto(U);await p.wait_for_selector('#welcome')
    await p.fill('#wE','ana@teste.com');await p.fill('#wP','senha123');await p.click('#wGo');await p.wait_for_selector('#modal.on >> text=Criar PIN')
    await p.evaluate("()=>{closeModal();TERMS_HUSH=true}");await p.evaluate(SEED);await p.evaluate("()=>{go('config');render()}");await p.click('#sgB');await p.check('[name=sg][value=novo]');await shot(p,'formulario')
    await p.fill('#sgT','O gráfico do Lucas podia ser maior');await go(p);ok('nome de paciente avisa','(Lucas)' in await msg(p) and not sent);await shot(p,'aviso_nome')
    await p.fill('#sgT','O gráfico podia ser maior, com lucasso');await go(p);await p.wait_for_function("!document.querySelector('#modal.on')")
    ok('enviou só o combinado',len(sent)==1 and set(sent[0])=={'kind','msg','app_ver','device'} and sent[0]['kind']=='novo' and 'gráfico podia' in sent[0]['msg'],sent);ok('agradece','Obrigado' in await p.inner_text('#toasts'))
    await p.evaluate("suggestModal()");ok('depois de enviar o texto some',await p.input_value('#sgT')=='')
    await p.fill('#sgT','Falar com Lucas do suporte');await go(p);await go(p);await p.wait_for_function("!document.querySelector('#modal.on')");ok('segundo toque envia mesmo com o nome',len(sent)==2)
    await p.evaluate("suggestModal()");await p.fill('#sgT','Dois toques seguidos');await p.evaluate("()=>{const b=$('#modal .acts .p');b.click();b.click()}");await p.wait_for_function("!document.querySelector('#modal.on')");ok('dois toques enviam uma vez',len(sent)==3,len(sent))
    await p.evaluate("suggestModal()");await p.fill('#sgT','Rascunho guardado');await p.evaluate("()=>{closeModal();suggestModal()}");ok('fechar sem querer não perde o texto',await p.input_value('#sgT')=='Rascunho guardado')
    for m,t in(('limite','5 sugestões'),('erro','Não consegui')):
        mode['v']=m;await go(p);await p.wait_for_function("document.querySelector('#sgE').style.display!=='none'");ok(m+' explica e mantém o texto',t in await msg(p) and await p.input_value('#sgT')=='Rascunho guardado' and await p.is_enabled('#modal .acts .p'),await msg(p))
        await p.fill('#sgT','Rascunho guardado')
    mode['v']='ok';await c.set_offline(True);await go(p);ok('sem internet avisa','sem internet' in await msg(p));await c.set_offline(False);ok('nada saiu nesses casos',len(sent)==3)
    await p.evaluate("()=>{closeModal();SUG.msg='';supportModal()}");ok('envio pelo app só na sugestão',not await p.is_visible('#spS'));await p.check('[name=sp][value="8"]');await p.fill('#spD','Vim pelo suporte');ok('suporte oferece o app',await p.is_visible('#spS'));await shot(p,'suporte');await p.click('#spS');ok('texto acompanha',(await tit(p)).startswith('Dar uma sugestão') and await p.input_value('#sgT')=='Vim pelo suporte');await p.evaluate("()=>{closeModal();SUG.msg=''}")
    # ---- painel do administrador
    async def ov(r):await r.fulfill(status=200,headers=CORS,content_type='application/json',body=json.dumps(True if 'is_admin' in r.request.url else dict(users=1,new7=0,active1=1,active7=1,errors24=0,errors7=0,rem_sent7=0,rem_pending=0,db_mb=1,files_mb=1,list=[{'id':'u1','nome':'Ana Teste','email':'ana@teste.com','created_at':'2026-12-01','rows':1}])))
    await c.route('**/rest/v1/rpc/**',ov);await p.evaluate("()=>{localStorage.setItem('iaba_admin','1');ADM.tab='sug';go('admin');render()}");await p.wait_for_selector('[data-sg]');x=await p.inner_text('#main');ok('painel mostra a sugestão','<b>Texto</b> de teste' in x and 'Ana Teste' in x and 'Sugestões (1)' in x,x);await shot(p,'painel')
    await p.click('[data-sg]');await p.wait_for_selector('text=Nenhuma sugestão nova');ok('marcar como vista',len(patch)==1 and 'id=eq.7' in patch[0][0] and list(patch[0][1])==['done_at'],patch)
    await c.close();ok('sem erro de programação',not errs,errs[:4]);return name,n,bad
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(**({'executable_path':'/usr/bin/google-chrome'} if os.path.exists('/usr/bin/google-chrome') else {}),args=['--no-sandbox']);f=0
        for r in await asyncio.gather(*[run(b,*v) for v in VPS if not sys.argv[1:] or v[0] in sys.argv[1:]],return_exceptions=True):
            if isinstance(r,Exception):print('EXC',str(r)[:700]);f=1;continue
            print(f'{r[0]}: {r[1]-len(r[2])}/{r[1]}');[print('  -',x) for x in r[2]];f|=bool(r[2])
        await b.close();sys.exit(f)
if __name__=='__main__':asyncio.run(main())
