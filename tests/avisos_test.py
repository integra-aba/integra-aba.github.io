"""Testa a cópia de segurança, a janela de novidades e o aceite dos termos.
Uso: python3 -m http.server 8765 (na raiz) e python3 tests/avisos_test.py"""
import asyncio,json,os,re,sys,tempfile
from playwright.async_api import async_playwright
from android_test import Cloud,LAY
U=os.environ.get('SWEEP_URL','http://localhost:8765/index.html');OUT='/tmp/avisos';os.makedirs(OUT,exist_ok=True)
VPS=[('celular',360,740,True),('tablet',820,1180,True),('pc',1280,800,False)]
SEED=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'seed.js'),encoding='utf-8').read()
D=864e5
async def run(b,name,w,h,touch):
    bad=[];n=0;errs=[]
    def ok(t,c,x=''):
        nonlocal n;n+=1
        if not c:bad.append(f'{t} {str(x)[:250]}')
    async def ctx(cl=None,init=''):
        c=await b.new_context(viewport={'width':w,'height':h},has_touch=touch,is_mobile=touch,locale='pt-BR',timezone_id='America/Sao_Paulo',accept_downloads=True)
        await c.add_init_script("try{localStorage.setItem('iaba_tips','off');"+init+"}catch(e){}")
        if cl:await c.route('https://otpueddkyyxwgteuyxmx.supabase.co/**',cl.sb)
        p=await c.new_page();p.set_default_timeout(7000);p.on('pageerror',lambda e:errs.append(str(e)[:200]));return c,p
    LOCAL="localStorage.setItem('iaba_test','1');"
    tit=lambda p:p.evaluate("document.querySelector('#modal.on h2')?.textContent||''")
    async def shot(p,k):
        for dk in (False,True):
            await p.evaluate(f"setTheme({{id:'{'escuro' if dk else 'puzzle'}',ac:'',dark:null}})");await p.wait_for_timeout(250);l=await p.evaluate(LAY);ok(f'{k} cabe na tela',not l,l);await p.screenshot(path=f"{OUT}/{name}_{k}_{'escuro' if dk else 'claro'}.png")
        await p.evaluate("setTheme({id:'puzzle',ac:'',dark:null})")
    async def click(p,t):await p.locator('#modal .acts button',has_text=t).click()
    async def baixa(p,f):
        async with p.expect_download() as d:await f()
        q=await (await d.value).path();return json.load(open(q,encoding='utf-8')),str(q)
    # ---- cópia de segurança (sem conta)
    c,p=await ctx(None,LOCAL);await p.goto(U);await p.wait_for_timeout(1200);await p.evaluate("()=>{navigator.canShare=undefined}")
    ok('conta nova não vê novidades antigas',not await tit(p) and await p.evaluate("localStorage.getItem('iaba_seenver')===String(APP_VER)"))
    await p.evaluate(SEED);await p.evaluate("()=>{go('inicio');render()}")
    ok('sem cópia: passo aberto e sem aviso',await p.locator('#bnB').count()==1 and await p.locator('#bkAv').count()==0)
    bk,_=await baixa(p,lambda:p.click('#bnB'));ok('sem arquivos, copia direto',len(bk['items'])>5 and not bk['files']);await p.wait_for_timeout(200)
    ok('depois da primeira cópia o passo fica feito',await p.locator('#bnB').count()==0 and await p.locator('#bkAv').count()==0)
    ha=lambda d:p.evaluate("d=>{const c=cfg();c.lastBackup=Date.now()-d*864e5;saveCfg();go('inicio');render();return !!$('#bkAv')}",d)
    ok('6 dias: sem aviso',not await ha(6));ok('8 dias: avisa',await ha(8));ok('8 dias: passo continua feito',await p.locator('#bnB').count()==0)
    for L in('foco','atalhos','completo'):
        await p.evaluate("L=>{cfg().homeLayout=L;saveCfg();render()}",L);ok('aviso no visual '+L,await p.locator('#bkAv').count()==1);await shot(p,'aviso_'+L)
    await p.click('#bkL');ok('lembrar amanhã esconde',await p.locator('#bkAv').count()==0);await p.wait_for_timeout(300);await p.reload();await p.wait_for_timeout(900);await p.evaluate("()=>{navigator.canShare=undefined}");ok('continua escondido hoje',await p.locator('#bkAv').count()==0)
    s=await p.evaluate("[cfg().bkSnooze-Date.now(),new Date(cfg().bkSnooze).getHours()]");ok('volta no começo de amanhã',0<s[0]<=D and s[1]==0,s)
    ok('volta depois do prazo',await p.evaluate("()=>{cfg().bkSnooze=Date.now()-1;render();return !!$('#bkAv')}"))
    await p.evaluate("()=>{go('config');render()}");ok('prazo padrão é 7 dias',await p.input_value('#bkD')=='7')
    for v,e in(('0',False),('30',False),('7',True)):
        await p.evaluate("()=>{go('config');render()}");await p.wait_for_timeout(100);await p.select_option('#bkD',v);await p.evaluate("()=>{go('inicio');render()}");ok('prazo '+v,(await p.locator('#bkAv').count()==1)==e)
    ok('escolhas ficam só no aparelho',await p.evaluate("['bkDays','bkSnooze'].every(k=>LOCAL_CFG.includes(k))"))
    await p.evaluate("async()=>{await putFile('pf1',new Blob(['conteudo do pdf'],{type:'application/pdf'}));put({id:'pf1',type:'material',kind:'pdf',title:'Apostila',dev:DEV.id});put({id:'pf2',type:'material',kind:'pdf',title:'De outro aparelho',dev:'outro'});render()}")
    ok('aviso fala dos arquivos','PDFs' in await p.inner_text('#bkAv'));await p.click('#bkG');ok('pergunta sobre os arquivos','1 arquivo' in await p.inner_text('#modal'));await shot(p,'escolha')
    bk,_=await baixa(p,lambda:click(p,'Só os registros'));ok('só registros vai sem arquivo',not bk['files']);await p.evaluate("()=>{cfg().lastBackup=Date.now()-9*864e5;render()}")
    await p.click('#bkG');bk,q=await baixa(p,lambda:click(p,'Cópia completa'));ok('completa leva o arquivo',list(bk['files'])==['pf1'],list(bk['files']));await p.wait_for_timeout(200);ok('avisa do arquivo que está em outro aparelho','outro aparelho' in await p.inner_text('#toasts'));ok('aviso some depois da cópia',await p.locator('#bkAv').count()==0)
    await p.evaluate("async()=>{await delFile('pf1');S.items.delete('sp0')}");await p.evaluate("()=>{go('config');render()}");await p.wait_for_timeout(100);await p.set_input_files('#bI',q);await p.wait_for_timeout(600)
    ok('restaurar traz paciente e arquivo',await p.evaluate("async()=>!!get('sp0')&&await (await getFile('pf1')).text()==='conteudo do pdf'"))
    await p.evaluate("()=>{window._bb=buildBackup;buildBackup=async f=>{if(f)throw new RangeError('x');return _bb(f)};exportBackup(true,true)}");await p.wait_for_timeout(200);ok('arquivos grandes demais: explica e oferece os registros',(await tit(p)).startswith('Não deu para incluir'));bk,_=await baixa(p,lambda:click(p,'Copiar só'));ok('copia os registros',len(bk['items'])>5)
    await p.evaluate("()=>{closeModal();go('config');render()}");await p.wait_for_timeout(200);await shot(p,'ajustes')
    await p.evaluate("()=>{$('#bkD').scrollIntoView({block:'center'})}");await p.screenshot(path=f'{OUT}/{name}_ajustes_copia.png')
    # ---- novidades: quem já usava
    await p.evaluate("()=>{localStorage.removeItem('iaba_seenver');localStorage.setItem('iaba_updated','93')}");await p.wait_for_timeout(300);await p.reload();await p.wait_for_function("document.querySelector('#modal.on')",timeout=9000)
    t=await p.inner_text('#modal');ok('novidades aparecem para quem já usava','Novidades' in t and 'Versão 93' in t and 'Versão 92' in t,t[:80]);ok('sem o aviso repetido de atualização','App atualizado' not in await p.inner_text('#toasts'));await shot(p,'novidades')
    await click(p,'Entendi');await p.wait_for_timeout(3500);ok('não volta',not await tit(p));await p.reload();await p.wait_for_timeout(4000);ok('nem depois de reabrir',not await tit(p))
    await p.evaluate("()=>{go('config');render()}");await p.click('#nwB');ok('dá para rever em Ajustes','Versão 92' in await p.inner_text('#modal'));await click(p,'Entendi')
    await p.evaluate("()=>{localStorage.setItem('iaba_seenver','92');taskModal(null,()=>{})}");await p.wait_for_timeout(3500);ok('não interrompe quem está numa janela',(await tit(p))!='Novidades');await p.evaluate("closeModal()");await p.wait_for_function("document.querySelector('#modal.on h2')?.textContent==='Novidades'");t=await p.inner_text('#modal');ok('mostra só o que é novo','Versão 92' not in t);await p.evaluate("closeModal()")
    await c.close()
    # ---- termos: conta antiga, sem aceite
    cl=Cloud();NEWSOK="localStorage.setItem('iaba_seenver','999');"
    async def pin(p):
        for k in '482916':await p.click(f'#lock [data-k="{k}"]')
        await p.wait_for_timeout(900)
    async def entra(p):
        await p.goto(U);await p.fill('#wE','ana@teste.com');await p.fill('#wP','senha123');await p.click('#wGo')
    c,p=await ctx(cl,NEWSOK);cl.users['ana@teste.com']='senha123';await p.goto(U);await p.wait_for_selector('#welcome')
    await p.click('[data-w=new]');await shot(p,'cadastro');await p.click('[data-w=in]');await entra(p)
    await p.wait_for_selector('#modal.on >> text=Criar PIN');ok('o PIN vem antes dos termos',await tit(p)=='Crie seu PIN');await click(p,'Criar PIN');await p.fill('[name=p1]','482916');await p.fill('[name=p2]','482916');await p.click('#modal .acts .p');await p.wait_for_timeout(1500);ok('termos esperam o código de recuperação','código' in (await tit(p)));await p.evaluate('closeModal()')
    await p.evaluate("()=>{navigator.canShare=undefined;syncNow()}");await p.wait_for_function("document.querySelector('#modal.on h2')?.textContent==='Termos de uso'",timeout=12000);await shot(p,'termos')
    hr=await p.evaluate("[...document.querySelectorAll('#modal a')].map(a=>a.getAttribute('href')+a.target)");ok('links dos termos e da política',hr==['termos.html_blank','privacidade.html_blank'],hr)
    bk,_=await baixa(p,lambda:click(p,'Fazer cópia'));ok('cópia antes de aceitar sai protegida',bk.get('enc')==1);await p.wait_for_function("document.querySelector('#modal.on h2')?.textContent==='Termos de uso'",timeout=9000)
    await click(p,'Agora não');ok('agora não: segue usando',not await tit(p) and not await p.evaluate("termsOk()"));await p.wait_for_timeout(600);await p.reload();await p.wait_for_timeout(5000);ok('não pergunta de novo',not await tit(p),await tit(p))
    await p.evaluate("()=>{go('config');render()}");await p.click('#tmB');await click(p,'Li e aceito');await p.wait_for_timeout(300);ok('aceite pelos Ajustes','Você aceitou os termos em' in await p.inner_text('#main') and await p.locator('#tmB').count()==0)
    a=await p.evaluate("cfg().terms");ok('guarda versão e data',a['v']==await p.evaluate("TERMS_V") and re.match(r'20\d\d-\d\d-\d\dT',a['at']),a)
    await p.evaluate("()=>{cfg().bkDays=30;saveCfg();return syncNow()}");await p.wait_for_timeout(700);sent=await p.evaluate("async d=>decItem(d)",cl.items['settings']['data']);ok('aceite sobe e prazo da cópia não','terms' in sent and not {'bkDays','bkSnooze','lastBackup'}&set(sent),list(sent));await c.close()
    c,p=await ctx(cl,NEWSOK);await entra(p);await p.wait_for_selector('#lock',timeout=9000);await pin(p);await p.wait_for_timeout(5000);ok('outro aparelho não pergunta',await p.evaluate("termsOk()") and not await tit(p),await tit(p));await c.close()
    # páginas públicas
    c,p=await ctx()
    for pg in('termos.html','privacidade.html','sobre.html'):
        for sc in('light','dark'):
            await p.emulate_media(color_scheme=sc);r=await p.goto(U.rsplit('/',1)[0]+'/'+pg);ok(pg+' abre',r.ok);ok(pg+' não vaza',await p.evaluate("document.documentElement.scrollWidth<=innerWidth"));
            if pg=='termos.html':await p.screenshot(path=f'{OUT}/{name}_termos_{sc}.png',full_page=True)
        for x in await p.evaluate("[...document.querySelectorAll('a[href]')].map(a=>a.href).filter(h=>h.startsWith(location.origin))"):ok('link '+x,(await c.request.get(x)).ok)
    await c.close();ok('sem erro de programação',not errs,errs[:4]);return name,n,bad
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(**({'executable_path':'/usr/bin/google-chrome'} if os.path.exists('/usr/bin/google-chrome') else {}),args=['--no-sandbox']);f=0
        for r in await asyncio.gather(*[run(b,*v) for v in VPS if not sys.argv[1:] or v[0] in sys.argv[1:]],return_exceptions=True):
            if isinstance(r,Exception):print('EXC',str(r)[:700]);f=1;continue
            print(f'{r[0]}: {r[1]-len(r[2])}/{r[1]}');[print('  -',x) for x in r[2]];f|=bool(r[2])
        await b.close();sys.exit(f)
if __name__=='__main__':asyncio.run(main())
