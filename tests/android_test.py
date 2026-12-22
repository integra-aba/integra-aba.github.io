"""Simula aparelhos Android (toque, tela, teclado, Chrome de celular) com nuvem e Google de mentira.
Uso: python3 -m http.server 8765 (na raiz) e python3 tests/android_test.py"""
import asyncio,json,os,re,datetime as dt
from urllib.parse import urlparse,parse_qs
from playwright.async_api import async_playwright
U=os.environ.get('SWEEP_URL','http://localhost:8765/index.html');OUT='/tmp/android';os.makedirs(OUT,exist_ok=True)
DEV=[('Galaxy S24',None),('Galaxy A55',None),('Galaxy S8',None),('Galaxy Tab S9 landscape',None),('Galaxy Z Fold 6 Cover',None),('Pixel 9',None),('Pixel 2',(320,533))]
VIEWS=['inicio','agenda','tarefas','pacientes','frequencia','supervisao','relatorios','estudar','caderno','slides','graficos','config']
GIS="""window.__pop='ok';window.google={accounts:{oauth2:{initTokenClient:c=>({requestAccessToken(){const m=window.__pop;setTimeout(()=>m==='ok'?c.callback({access_token:'t',expires_in:3600}):m==='negado'?c.callback({error:'access_denied'}):c.error_callback({type:m}),20)}}),hasGrantedAllScopes:()=>window.__pop2!=='falta',revoke(t,f){f()}}}}"""
CORS={'access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-allow-methods':'*','access-control-expose-headers':'*'}
class Cloud:
    def __init__(s):s.users={};s.items={};s.k=0;s.g={};s.gc=[];s.delay=0;s.conf=False;s.pend=set();s.rs=0;s.rem=[]
    async def sb(s,r):
        q=r.request;u=urlparse(q.url);Q={k:v[0] for k,v in parse_qs(u.query).items()}
        if s.delay:await asyncio.sleep(s.delay)
        async def out(c,j):await r.fulfill(status=c,headers=CORS,content_type='application/json',body=json.dumps(j))
        if q.method=='OPTIONS':return await r.fulfill(status=204,headers=CORS)
        b=json.loads(q.post_data) if q.post_data else {}
        ses=lambda e:{'access_token':'a','refresh_token':'r','expires_in':3600,'user':{'id':'u1','email':e}}
        if '/auth/v1/signup' in u.path:
            if b['email'] in s.users:return await (out(200,{'id':'x','email':b['email'],'identities':[]}) if s.conf else out(422,{'msg':'User already registered'}))
            s.users[b['email']]=b['password']
            if s.conf:s.pend.add(b['email']);return await out(200,{'id':'u2','email':b['email'],'identities':[{'id':'1'}]})
            return await out(200,ses(b['email']))
        if '/auth/v1/token' in u.path:
            if Q.get('grant_type')=='refresh_token':return await out(200,ses(next(iter(s.users))))
            if b['email'] in s.pend:return await out(400,{'msg':'Email not confirmed'})
            return await (out(200,ses(b['email'])) if s.users.get(b['email'])==b['password'] else out(400,{'msg':'Invalid login credentials'}))
        if u.path.endswith('/resend'):s.rs+=1;return await out(200,{})
        if u.path.endswith('/rest/v1/reminders') and q.method=='POST':s.rem+=b;return await out(201,[])
        if u.path.endswith('/rest/v1/items'):
            if q.method=='POST':
                for x in b:s.k+=1;x['synced_at']=(dt.datetime(2026,12,22,12)+dt.timedelta(seconds=s.k)).isoformat()+'+00:00';s.items[x['id']]=x
                return await out(201,[])
            if Q.get('id')=='eq.__lock':return await out(200,[s.items['__lock']] if '__lock' in s.items else [])
            return await out(200,sorted([x for x in s.items.values() if x['id']!='__lock'],key=lambda x:x['synced_at']))
        return await out(200,False if 'is_admin' in u.path else [])
    async def goog(s,r):
        q=r.request
        if q.method=='OPTIONS':return await r.fulfill(status=204,headers=CORS)
        p=urlparse(q.url).path
        if p.endswith('calendarList'):j={'items':[{'id':'a@gmail.com','summary':'a','primary':True}]+s.gc}
        elif p.endswith('/calendars'):j=dict(json.loads(q.post_data),id='c1');s.gc.append(j)
        elif q.method=='GET':j={'items':[],'nextSyncToken':'1'}
        else:j=json.loads(q.post_data or '{}');s.g[j.get('id','')]=j
        await r.fulfill(status=200,headers=CORS,content_type='application/json',body=json.dumps(j))
LAY=r'''()=>{const o=[],W=innerWidth,E=document.documentElement;if(E.scrollWidth>W+2)o.push('página vaza '+E.scrollWidth+'>'+W);
 const root=document.querySelector('#welcome,#lock')||(document.querySelector('#modal.on')||document.querySelector('#main'));
 for(const e of root.querySelectorAll('button,input,select,a')){const r=e.getBoundingClientRect(),c=getComputedStyle(e);if(!r.width||c.visibility==='hidden'||e.type==='file')continue;let p=e.parentElement,sc=false;while(p&&p!==document.body){if(/auto|scroll|hidden/.test(getComputedStyle(p).overflowX)&&p.scrollWidth>p.clientWidth+2)sc=true;p=p.parentElement}
  if(!sc&&(r.right>W+2||r.left<-2))o.push('fora da tela: '+(e.innerText||e.name||e.id||e.tagName).trim().slice(0,30));
  if(e.matches('input.in,select.in')&&parseFloat(c.fontSize)<16)o.push('letra <16px no campo '+(e.id||e.name))}
 return[...new Set(o)].slice(0,8)}'''
async def run(pw,b,name,size):
    R=[];tag=re.sub(r'\W+','_',name+(' mini' if size else ''));cl=Cloud();errs=[]
    def ok(n,c,x=''):R.append((bool(c),n,str(x)[:300]))
    async def ctx():
        d=dict(pw.devices[name]);d.pop('default_browser_type',None)
        if size:d['viewport']={'width':size[0],'height':size[1]};d['screen']=d['viewport']
        c=await b.new_context(**d,locale='pt-BR',timezone_id='America/Sao_Paulo')
        await c.route('https://otpueddkyyxwgteuyxmx.supabase.co/**',cl.sb);await c.route('https://www.googleapis.com/**',cl.goog)
        await c.route('https://accounts.google.com/**',lambda r:r.fulfill(status=200,content_type='text/javascript',body=GIS))
        await c.add_init_script("try{localStorage.setItem('iaba_tips','off')}catch(e){}")
        p=await c.new_page();p.set_default_timeout(6000);p.on('pageerror',lambda e:errs.append(str(e)[:200]));return c,p
    async def shot(p,n):await p.screenshot(path=f'{OUT}/{tag}_{n}.png')
    async def teclado(p,sel,alvos,n):
        """teclado aberto: sobra ~45% da altura; tudo precisa continuar alcançável"""
        v=p.viewport_size;await p.tap(sel);await p.set_viewport_size({'width':v['width'],'height':max(230,int(v['height']*.45))});await p.wait_for_timeout(200)
        bad=await p.evaluate("""a=>a.filter(s=>{const e=document.querySelector(s);if(!e)return true;e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return r.top<-1||r.bottom>innerHeight+1})""",alvos)
        await shot(p,'teclado_'+n);await p.set_viewport_size(v);await p.wait_for_timeout(100);ok('teclado aberto: '+n,not bad,bad)
    async def pin(p,s):
        for k in s:await p.tap(f'#lock [data-k="{k}"]')
        await p.wait_for_timeout(900)
    c=None
    try:
        c,p=await ctx();await p.goto(U);await p.wait_for_selector('#welcome');await p.wait_for_timeout(300);ok('tela de entrada',not (l:=await p.evaluate(LAY)),l);await shot(p,'entrar')
        await p.tap('#welcome [data-w=new]');ok('tela de cadastro',not (l:=await p.evaluate(LAY)),l);await teclado(p,'#wP2',['#welcome .lkl','[data-w=in]','#wN','#wE','#wP','#wP2','#wT','#wGo'],'cadastro')
        await p.fill('#wN','Bia Teste');await p.fill('#wE','bia@teste.com');await p.fill('#wP','senha123');await p.fill('#wP2','senha124');await p.tap('#wGo');ok('senhas diferentes avisam','não são iguais' in await p.inner_text('#wErr'))
        await p.fill('#wP2','senha123');await p.tap('#wGo');ok('sem marcar os termos não cria a conta','termos' in await p.inner_text('#wErr') and not cl.users,cl.users);await p.tap('#wT');await p.tap('#wGo');await p.wait_for_selector('#welcome',state='detached');ok('aceite dos termos fica guardado',await p.evaluate('termsOk()'))
        await p.wait_for_selector('#modal.on >> text=Criar PIN',timeout=9000);await shot(p,'pedir_pin');await p.locator('#modal .acts button',has_text='Criar PIN').tap();await p.wait_for_selector('[name=p1]')
        await teclado(p,'[name=p2]',['[name=p1]','[name=p2]','#modal .acts .p'],'PIN');await p.fill('[name=p1]','482916');await p.fill('[name=p2]','482916');await p.tap('#modal .acts .p');await p.wait_for_timeout(1500)
        t=await p.inner_text('#modal');rec=re.search(r'[A-Z0-9]{4}(-[A-Z0-9]{4}){3}',t);ok('mostra o código de recuperação',rec,t[:100]);ok('código cabe na tela',not (l:=await p.evaluate(LAY)),l);await shot(p,'codigo')
        await p.locator('#modal .acts button').last.tap();await p.wait_for_timeout(500)
        if await p.locator('#modal.on').count():await p.evaluate('closeModal()')
        try:
            await p.wait_for_selector('#tour',timeout=6000);await shot(p,'tutorial');b1=await p.evaluate("(()=>{const r=document.querySelector('#tour').getBoundingClientRect();return[r.left>=-1,r.right<=innerWidth+1,document.querySelector('#tNx')?true:false]})()");ok('tutorial cabe',all(b1),b1);await p.tap('#tSk')
        except Exception as e:ok('tutorial abre',False,e)
        await p.evaluate("put({id:'pz',type:'patient',nome:'Lia Prado',ativo:true});put({id:'ez',type:'event',kind:'atendimento',patient:'pz',title:'Atendimento – Lia Prado',date:todayS(),start:'09:00',end:'10:00',rep:'none'})")
        await p.evaluate('syncNow()');await p.wait_for_timeout(700);ok('dados sobem criptografados','pz' in cl.items and 'Lia' not in json.dumps(cl.items),list(cl.items))
        await p.evaluate("(()=>{put({id:'at1',type:'at',nome:'Bia Souza',email:'bia.at@teste.com'});put({id:'er',type:'event',kind:'atendimento',patient:'pz',title:'x',ats:['at1'],date:addDays(todayS(),1),start:'09:00',end:'10:00',rep:'none'})})()");await p.evaluate('scheduleReminders()')
        r0=cl.rem[0] if cl.rem else {};ok('lembrete vai só com os dados do compromisso',set(r0)=={'user_id','ev_key','to_email','send_at','parts'} and r0['parts']['p']=='Lia Prado' and r0['parts']['s']=='09:00',r0);await p.evaluate("(()=>{for(const i of['er','at1'])del(i)})()")
        for v in VIEWS:
            await p.evaluate(f"go('{v}');render()");await p.wait_for_timeout(150);l=await p.evaluate(LAY);ok('tela '+v,not l,l)
        await p.evaluate("go('agenda');render();eventModal(null,{date:todayS()},()=>render())");await p.wait_for_timeout(200);ok('janela de compromisso',not (l:=await p.evaluate(LAY)),l);await teclado(p,'#modal [name=title]',['#modal [name=title]','#modal [name=notes]','#modal .acts .p'],'compromisso')
        await p.evaluate('closeModal()')
        # fechar e abrir de novo, PIN vencido
        await p.reload();await p.wait_for_timeout(900);ok('reabrir não pede login',not await p.locator('#welcome').count() and not await p.locator('#lock').count())
        await p.evaluate("untilSet(0)");await p.reload();await p.wait_for_selector('#lock');await p.wait_for_timeout(200);ok('tela do PIN cabe',not (l:=await p.evaluate(LAY)),l);await shot(p,'pin')
        h=await p.evaluate("[...document.querySelectorAll('#lock [data-k]')].every(e=>{const r=e.getBoundingClientRect();return r.width>=44&&r.height>=44})");ok('teclas do PIN boas para o dedo',h)
        r=await p.evaluate("(()=>{const L=document.querySelector('#lock'),k=L.querySelector('.lkl');L.scrollTop=0;const a=k.getBoundingClientRect().top>=-1;L.scrollTop=9999;const z=document.querySelector('#lkF').getBoundingClientRect().bottom<=innerHeight+1;return[a,z]})()");ok('PIN: topo e fim alcançáveis',all(r),r)
        await pin(p,'111111');ok('PIN errado avisa','incorreto' in await p.inner_text('#lock'));await pin(p,'482916');ok('PIN certo abre',not await p.locator('#lock').count())
        # girar
        v=p.viewport_size;await p.evaluate("untilSet(0);lockNow()");await p.set_viewport_size({'width':v['height'],'height':v['width']});await p.wait_for_timeout(200);await shot(p,'pin_deitado')
        r=await p.evaluate("(()=>{const L=document.querySelector('#lock');L.scrollTop=0;const a=L.querySelector('.lkl').getBoundingClientRect().top>=-1;L.scrollTop=9999;return[a,document.querySelector('#lkF').getBoundingClientRect().bottom<=innerHeight+1]})()");ok('PIN deitado: topo e fim alcançáveis',all(r),r);await p.set_viewport_size(v);await pin(p,'482916')
        # botão voltar do Android com janela aberta
        await p.evaluate("go('pacientes')");await p.wait_for_timeout(150);await p.evaluate("go('agenda')");await p.wait_for_timeout(150);await p.evaluate("eventModal(null,{date:todayS()},()=>{})");await p.wait_for_timeout(150);await p.go_back();await p.wait_for_timeout(300);s=await p.evaluate("[!!document.querySelector('#modal.on'),route().v]");ok('voltar fecha a janela e fica na tela',s==[False,'agenda'],s);await p.evaluate("closeModal()")
        # Google
        await p.evaluate("go('config');render()");await p.wait_for_timeout(200);await p.locator('#gcOpen').scroll_into_view_if_needed();await p.tap('#gcOpen');await p.wait_for_timeout(300);await shot(p,'google');go=p.locator('#modal .acts .p')
        for m,msg in [('popup_failed_to_open','pop-ups'),('popup_closed','fechada'),('negado','não foi dada')]:
            await p.evaluate(f"window.__pop='{m}'");await go.tap();await p.wait_for_timeout(200);ok('Google '+m,msg in await p.inner_text('#toasts'),await p.inner_text('#toasts'))
        await p.evaluate("window.__pop='ok'");await go.tap();await p.wait_for_timeout(1500);ok('Google conecta e envia',len(cl.g)==1 and 'L. P.' in json.dumps(cl.g,ensure_ascii=False) and 'Lia' not in json.dumps(cl.g),cl.g);ok('opções do Google cabem',not (l:=await p.evaluate(LAY)),l);await shot(p,'google_ok');await p.evaluate('closeModal()')
        # sem internet
        await p.wait_for_timeout(500);await p.evaluate("navigator.serviceWorker.ready.then(()=>1)");await c.set_offline(True)
        try:await p.reload(timeout=8000);await p.wait_for_timeout(800);ok('abre sem internet',await p.evaluate("!!get('pz')"));await p.evaluate("go('agenda');render()")
        except Exception as e:ok('abre sem internet',False,e)
        await c.set_offline(False);await c.close()
        # segundo aparelho: conta que já existe
        c,p=await ctx();cl.delay=.6;await p.goto(U);await p.wait_for_selector('#welcome');await p.fill('#wE','Bia@teste.com ');await p.fill('#wP','errada12');await p.tap('#wGo');await p.wait_for_timeout(1000);ok('senha errada avisa','incorretos' in await p.inner_text('#wErr'),await p.inner_text('#wErr'))
        await p.fill('#wE','bia@teste.com');await p.fill('#wP','senha123');await p.tap('#wGo');ok('botão mostra que está entrando',await p.locator('#wGo').is_disabled());await p.wait_for_selector('#lock',timeout=9000);ok('outro aparelho pede o PIN da conta',True);await pin(p,'482916');await p.wait_for_timeout(5500);ok('dados voltam da nuvem',await p.evaluate("!!get('pz')&&!!get('ez')"),await p.evaluate("SY.err"));await shot(p,'final')
        await p.tap('#main') if False else None
        await c.close();c,p=await ctx();cl.delay=0;await p.goto(U);await p.wait_for_selector('#welcome');await p.tap('[data-w=new]');await p.fill('#wN','B');await p.fill('#wE','bia@teste.com');await p.fill('#wP','senha123');await p.fill('#wP2','senha123');await p.tap('#wT');await p.tap('#wGo');await p.wait_for_timeout(400);ok('e-mail já cadastrado avisa','já tem conta' in await p.inner_text('#wErr'),await p.inner_text('#wErr'))
        # com a confirmação de e-mail ligada
        cl.conf=True;await p.tap('#wGo');await p.wait_for_timeout(400);ok('confirmação ligada: e-mail já cadastrado avisa','já tem conta' in await p.inner_text('#wErr'),await p.inner_text('#wErr'))
        await p.fill('#wE','nova@teste.com');await p.tap('#wGo');await p.wait_for_selector('#wRs');ok('pede para confirmar o e-mail','nova@teste.com' in await p.inner_text('#welcome') and not (l:=await p.evaluate(LAY)),l if 'l' in dir() else '');await shot(p,'confirmar');await p.tap('#wRs');await p.wait_for_timeout(300);ok('envia o link de novo',cl.rs==1)
        await p.tap('#wBk');await p.fill('#wE','nova@teste.com');await p.fill('#wP','senha123');await p.tap('#wGo');await p.wait_for_timeout(400);ok('entrar sem confirmar explica e oferece o link','Confirme o e-mail' in await p.inner_text('#wErr') and await p.locator('#wErr button').count()==1);await shot(p,'nao_confirmado')
        cl.pend.clear();await p.goto('about:blank');await p.goto(U+'#access_token=a&refresh_token=r&expires_in=3600&type=signup');await p.wait_for_timeout(1500);ok('link do e-mail entra no app',not await p.locator('#welcome').count())
    except Exception as e:
        ok('roteiro completo',False,repr(e));
        try:await shot(p,'erro')
        except Exception:pass
    if c:await c.close()
    ok('sem erro de programação',not errs,errs);return name+(' (tela 320)' if size else ''),R
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None,args=['--no-sandbox'])
        S=asyncio.Semaphore(4)
        async def one(d):
            async with S:return await run(pw,b,*d)
        for n,R in await asyncio.gather(*[one(d) for d in DEV]):
            print(f'{n}: {sum(r[0] for r in R)} de {len(R)}');[print('   FALHOU',r[1],r[2]) for r in R if not r[0]]
        await b.close()
if __name__=='__main__':asyncio.run(main())
