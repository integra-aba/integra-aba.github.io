"""Testa a sincronização com o Google Agenda contra um Google de mentira (nada sai daqui).
Uso: python3 -m http.server 8765 (na raiz) e python3 tests/gcal_test.py"""
import asyncio,json,os,re,copy,datetime as dt
from urllib.parse import urlparse,parse_qs,unquote
from playwright.async_api import async_playwright
U=os.environ.get('SWEEP_URL','http://localhost:8765/index.html');SEED=open(os.path.dirname(os.path.abspath(__file__))+'/seed.js').read()
class G:
    def __init__(s):s.cals={'eu@gmail.com':{'id':'eu@gmail.com','summary':'eu@gmail.com','primary':True}};s.ev={};s.n=0;s.log=[];s.fail=None
    def stamp(s,e):
        s.n+=1;e['_n']=s.n;e['updated']=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(milliseconds=5)).isoformat().replace('+00:00','Z')
    def put(s,cal,e):s.ev.setdefault(cal,{})[e['id']]=e;s.stamp(e);return e
    def handle(s,m,url,body):
        u=urlparse(url);p=[unquote(x) for x in u.path.split('/calendar/v3/')[1].split('/')];q={k:v[0] for k,v in parse_qs(u.query).items()};s.log.append((m,'/'.join(p)))
        if s.fail:return s.fail,{'error':{'errors':[{'reason':'x'}]}}
        if p[0]=='users':return 200,{'items':list(s.cals.values())}
        if len(p)==1:
            c={'id':f'cal{len(s.cals)}@group','summary':body['summary'],'description':body['description']};s.cals[c['id']]=c;return 200,c
        cal=p[1]
        if cal not in s.cals:return 404,{}
        E=s.ev.setdefault(cal,{})
        if len(p)==3 and m=='GET':
            if q.get('syncToken')=='velho':return 410,{}
            since=int(q.get('syncToken','0'));return 200,{'items':[e for e in E.values() if e['_n']>since and (since or e['status']!='cancelled')],'nextSyncToken':str(s.n)}
        if len(p)==3:
            if body['id'] in E:return 409,{}
            assert re.fullmatch('[a-v0-9]{5,1024}',body['id']),body['id'];return 200,s.put(cal,copy.deepcopy(body))
        if len(p)==5:
            return 200,{'items':[e for e in E.values() if e.get('recurringEventId')==p[3]]}
        e=E.get(p[3])
        if not e:return 404,{}
        if m=='DELETE':
            if e['status']=='cancelled':return 410,{}
            e['status']='cancelled';s.stamp(e);return 204,None
        def mg(a,b):
            for k,v in b.items():
                if v is None:a.pop(k,None)
                elif isinstance(v,dict):mg(a.setdefault(k,{}),v)
                else:a[k]=v
        mg(e,body);s.stamp(e);return 200,e
GIS="""window.__auth=0;window.google={accounts:{oauth2:{initTokenClient:c=>({requestAccessToken(){window.__auth++;setTimeout(()=>c.callback({access_token:'t',expires_in:3600}),5)}}),hasGrantedAllScopes:()=>true,revoke(t,f){f()}}}}"""
async def device(b,g,store=None):
    c=await b.new_context(viewport={'width':1280,'height':900},timezone_id='America/Sao_Paulo');await c.add_init_script("localStorage.setItem('iaba_tips','off');localStorage.setItem('iaba_welcomed','1');localStorage.setItem('iaba_test','1');localStorage.setItem('iaba_tour','done')")
    async def gis(r):await r.fulfill(status=200,content_type='text/javascript',body=GIS)
    async def api(r):
        if r.request.method=='OPTIONS':return await r.fulfill(status=204,headers={'access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-allow-methods':'*'})
        s,j=g.handle(r.request.method,r.request.url,json.loads(r.request.post_data) if r.request.post_data else None)
        await r.fulfill(status=s,headers={'access-control-allow-origin':'*'},content_type='application/json',body='' if j is None else json.dumps(j))
    await c.route('https://accounts.google.com/**',gis);await c.route('https://www.googleapis.com/**',api)
    p=await c.new_page();p.errs=[];p.on('pageerror',lambda e:p.errs.append(str(e)));p.on('console',lambda m:p.errs.append(m.text) if 'google agenda' in m.text else None)
    await p.goto(U);await p.wait_for_timeout(700);return p
async def sync(p):await p.evaluate("(async()=>{while(GC.busy)await new Promise(r=>setTimeout(r,20));clearTimeout(GC.t);await gcSync();clearTimeout(GC.t)})()")
R=[]
def ok(n,c,x=''):R.append(bool(c));print('ok  ' if c else 'FALHOU',n,'' if c else x)
async def main():
  async with async_playwright() as pw:
    b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None,args=['--no-sandbox'])
    g=G();p=await device(b,g);await p.evaluate(SEED);T=await p.evaluate('todayS()');add=lambda n:(dt.date.fromisoformat(T)+dt.timedelta(n)).isoformat()
    J=p.evaluate;await J("gcLib()");await J("gcConnect()");await sync(p)
    cal=[k for k in g.cals if k!='eu@gmail.com'];ok('cria uma agenda própria',len(cal)==1);cal=cal[0];E=g.ev[cal]
    by=lambda i:E['iaba'+i.encode().hex()]
    ok('envia os 3 compromissos',len(E)==3,E);ok('iniciais do paciente',by('ev1')['summary']=='Supervisão – L. P.',by('ev1')['summary'])
    ok('nome não vaza',not re.search('Lucas|Prado|Clara|Souza|Ana Paula',json.dumps(E)));ok('repetição',by('ev1')['recurrence']==['RRULE:FREQ=WEEKLY'])
    n0=g.n;await sync(p);await sync(p);ok('sem mudança não reenvia',g.n==n0,g.log[-6:])
    # Google -> app
    e=by('ev2');e['start']['dateTime']=add(1)+'T18:30:00Z';e['end']['dateTime']=add(1)+'T19:30:00Z';g.stamp(e);await sync(p)
    x=await J("get('ev2')");ok('mudança de horário no Google (fuso)',(x['date'],x['start'],x['end'])==(add(1),'15:30','16:30'),x)
    g.put(cal,{'id':'novo1','status':'confirmed','summary':'Dentista','start':{'date':add(3)},'end':{'date':add(4)}});await sync(p)
    x=await J("get('gcnovo1')");ok('compromisso novo do Google',x and x['title']=='Dentista' and x['allday'] and x['date']==add(3),x)
    e=by('ev1');e['summary']='Outro nome';g.stamp(e);await sync(p);ok('título com iniciais não troca o do app',(await J("get('ev1').title"))=='Supervisão – Lucas Prado')
    # app -> Google
    await J("(()=>{const i=get('gcnovo1');i.allday=false;i.start='08:00';i.end='09:00';put(i)})()");await sync(p)
    ok('editar no app muda no Google',E['novo1']['start'].get('dateTime')==add(3)+'T08:00:00' and 'date' not in E['novo1']['start'],E['novo1']);ok('título do Google preservado',E['novo1']['summary']=='Dentista')
    await J(f"(()=>{{const i=get('ev1');i.skip=['{add(7)}'];put(i)}})()");await sync(p);ok('pular um dia',f"T090000" in by('ev1')['recurrence'][1] and add(7).replace('-','') in by('ev1')['recurrence'][1],by('ev1'))
    # mudar só um dia / este e os próximos numa repetição que veio do Google
    g.put(cal,{'id':'serie9','status':'confirmed','summary':'Yoga','start':{'dateTime':add(1)+'T07:00:00-03:00','timeZone':'America/Sao_Paulo'},'end':{'dateTime':add(1)+'T08:00:00-03:00','timeZone':'America/Sao_Paulo'},'recurrence':['RRULE:FREQ=WEEKLY']});await sync(p);N=set(E)
    await J(f"(()=>{{const i=get('gcserie9'),o='{add(8)}';evApply(i,o,evPlan(i,o,{{date:'{add(9)}',start:'10:00',end:'11:00'}},'um'))}})()");await sync(p);nv=[E[k] for k in set(E)-N]
    ok('só um dia: some da repetição no Google',add(8).replace('-','') in ''.join(E['serie9']['recurrence'][1:]),E['serie9']);ok('só um dia: vira outro compromisso',len(nv)==1 and nv[0]['start']['dateTime']==add(9)+'T10:00:00' and not nv[0].get('recurrence'),nv);N=set(E)
    await J(f"(()=>{{const i=get('gcserie9'),o='{add(15)}';evApply(i,o,evPlan(i,o,{{date:'{add(16)}',start:'06:00',end:'07:00'}},'prox'))}})()");await sync(p);nv=[E[k] for k in set(E)-N]
    ok('próximos: a repetição antiga termina antes','UNTIL='+add(15).replace('-','') in E['serie9']['recurrence'][0] and E['serie9']['start']['dateTime'].startswith(add(1)),E['serie9']);ok('próximos: repetição nova separada',len(nv)==1 and nv[0]['start']['dateTime']==add(16)+'T06:00:00' and nv[0]['recurrence'][0]=='RRULE:FREQ=WEEKLY',nv)
    k0=await J("all('event').length");n0=g.n;await sync(p);await sync(p);ok('depois da troca nada se repete',await J("all('event').length")==k0 and g.n==n0,g.log[-6:])
    for x in [k for k in E if k=='serie9' or k in {y['id'] for y in E.values() if y.get('summary')=='Yoga'}]:E[x]['status']='cancelled';g.stamp(E[x])
    await sync(p)
    await J("del('gcnovo1')");await sync(p);ok('excluir no app exclui no Google',E['novo1']['status']=='cancelled')
    await J("(()=>{const i=S.items.get('gcnovo1');delete i.deleted;put(i)})()");await sync(p);ok('restaurar da lixeira volta ao Google',E['novo1']['status']=='confirmed')
    # exceções
    m='iaba'+b'ev1'.hex();g.put(cal,{'id':m+'_a','recurringEventId':m,'status':'cancelled','originalStartTime':{'dateTime':add(14)+'T09:00:00-03:00'}})
    g.put(cal,{'id':m+'_b','recurringEventId':m,'status':'confirmed','summary':'Supervisão – L. P.','originalStartTime':{'dateTime':add(21)+'T09:00:00-03:00'},'start':{'dateTime':add(22)+'T10:00:00-03:00'},'end':{'dateTime':add(22)+'T11:00:00-03:00'}})
    n1=g.n;await sync(p);x=await J("get('ev1')");y=await J(f"itemsOn('{add(22)}').map(o=>o.it)")
    ok('um dia apagado no Google some do app',not await J(f"itemsOn('{add(14)}').some(o=>o.it.id==='ev1')"));ok('um dia movido no Google',not await J(f"itemsOn('{add(21)}').some(o=>o.it.id==='ev1')") and any(i.get('patient')=='sp0' and i['start']=='10:00' and i['title']=='Supervisão – Lucas Prado' for i in y),y)
    await sync(p);ok('exceções não geram reenvio',g.n==n1,g.log[-5:])
    # presença protegida
    e=by('ev3');e['status']='cancelled';g.stamp(e);await sync(p);x=await J("get('ev3')");ok('apagar no Google mantém as presenças',x and x['st'] and x['until']==max(add(-1),*x['st']),x);await sync(p);ok('e não volta para o Google',e['status']=='cancelled')
    await J(f"put({{id:'ser',type:'event',kind:'atendimento',patient:'sp2',title:'Atendimento – Bernardo Lima',date:'{add(-14)}',start:'10:00',end:'11:00',rep:'weekly',st:{{'{add(-7)}':'realizado'}}}})");await sync(p)
    e=by('ser');e['start']['dateTime']=add(-13)+'T16:00:00-03:00';e['end']['dateTime']=add(-13)+'T17:00:00-03:00';g.stamp(e);await sync(p)
    ok('série com presenças: passado intacto',await J(f"itemsOn('{add(-7)}').some(o=>o.it.id==='ser'&&o.it.start==='10:00')"));z=await J(f"itemsOn('{add(1)}').filter(o=>o.it.patient==='sp2').map(o=>o.it)")
    ok('série com presenças: futuro no horário novo',len(z)==1 and z[0]['start']=='16:00' and z[0]['title']=='Atendimento – Bernardo Lima',z);ok('sem nome vazado depois de dividir',e['summary']=='Atendimento – B. L.',e['summary']);n2=g.n;await sync(p);await sync(p);ok('estável depois de dividir',g.n==n2,g.log[-6:])
    # repetição que o app não tem
    g.put(cal,{'id':'seg','status':'confirmed','summary':'Inglês','start':{'dateTime':T+'T20:00:00-03:00'},'end':{'dateTime':T+'T21:00:00-03:00'},'recurrence':['RRULE:FREQ=WEEKLY;BYDAY=MO,WE,FR']})
    insts=[{'id':f'seg_{i}','recurringEventId':'seg','status':'confirmed','summary':'Inglês','start':{'dateTime':add(i)+'T20:00:00-03:00'},'end':{'dateTime':add(i)+'T21:00:00-03:00'}} for i in (1,3,5)]
    old=g.handle
    def h(m,u,b_):
        return (200,{'items':[i for i in insts if E.get(i['id'],i).get('status')!='cancelled']}) if '/instances' in u else old(m,u,b_)
    g.handle=h;await sync(p);ok('repetição complexa entra dia a dia',await J("all('event').filter(i=>i.gexp==='seg').length")==3)
    e=E['seg'];e['status']='cancelled';g.stamp(e);await sync(p);ok('apagar a repetição complexa remove os dias',await J("all('event').filter(i=>i.gexp==='seg').length")==0)
    g.put(cal,{'id':'viagem','status':'confirmed','summary':'Viagem','start':{'date':add(10)},'end':{'date':add(13)}});await sync(p);ok('evento de vários dias',await J(f"[{','.join(repr(add(i)) for i in (9,10,12,13))}].map(d=>itemsOn(d).some(o=>o.it.title==='Viagem'))")==[False,True,True,False])
    # segundo aparelho
    n3=g.n;items=await J("[...S.items.values()]");p2=await device(b,g);await p2.evaluate("async a=>{for(const i of a){S.items.set(i.id,i);await idbReq('items','readwrite',s=>s.put(i))}}",items);await p2.evaluate("gcLib()");await p2.evaluate("gcConnect()");await sync(p2)
    ok('segundo aparelho não duplica nem reescreve',g.n==n3 and len(await p2.evaluate("all('event')"))==len(await J("all('event')")),(g.n-n3,g.log[-8:]))
    ok('não cria outra agenda',len(g.cals)==2)
    # sync token vencido, privacidade, só ida, sessão vencida
    await J("(()=>{const l=gcL();l.sync='velho';gcLS(l)})()");await sync(p);ok('histórico vencido: refaz sem erro',await J("!GC.err&&gcL().sync!=='velho'"))
    await J("gcSet({priv:'full'})");await sync(p);ok('nome completo quando escolhido',by('ev1')['summary']=='Supervisão – Lucas Prado');await J("gcSet({priv:'ini'})");await sync(p);ok('volta às iniciais',by('ev1')['summary']=='Supervisão – L. P.')
    await J("gcSet({mode:'up'})");g.put(cal,{'id':'nada1','status':'confirmed','summary':'X','start':{'date':add(2)},'end':{'date':add(3)}});await sync(p);ok('só do app para o Google não importa',not await J("!!get('gcnada1')"))
    await J("gcSet({mode:'both'})");g.fail=401;await sync(p);ok('permissão vencida: pede toque',await J("!gcTok()&&/Toque/.test(gcStatus().t)"));g.fail=None
    await J("go('agenda');render()");await p.wait_for_timeout(200);ok('botão na Agenda',await p.locator('[data-gcgo]').is_visible());await p.click('[data-gcgo]');await p.wait_for_timeout(800);ok('um toque renova',await J("!!gcTok()&&!!get('gcnada1')"))
    nev=len(E);cnt=await J("all('event').length");await J("gcOff()");ok('desconectar mantém tudo',await J("all('event').length")==cnt);await J("gcConnect()");await sync(p);ok('reconectar não duplica',(len(E),await J("all('event').length"))==(nev,cnt),(nev,len(E)))
    await J("delete g_x,0") if False else None
    g.cals.pop(cal);await sync(p);ok('agenda apagada no Google não apaga o app',await J("all('event').length")==cnt and 'não existe mais' in await J("GC.err"))
    await J("gcConnect()");await sync(p);nc=[k for k in g.cals if k!='eu@gmail.com'][0];ok('recria e reenvia',sum(e['status']=='confirmed' for e in g.ev[nc].values())>=4,g.ev.get(nc));n4=g.n;await sync(p);ok('estável na agenda nova',g.n==n4)
    os.makedirs('/tmp/gc',exist_ok=True)
    await J("go('config');render()");await J("gcModal()");await p.wait_for_timeout(300);await p.screenshot(path='/tmp/gc/modal.png')
    await p.set_viewport_size({'width':412,'height':860});await p.wait_for_timeout(200);await p.screenshot(path='/tmp/gc/mob.png');await J("closeModal()");await J("$('#gcOpen').scrollIntoView({block:'center'})");await p.screenshot(path='/tmp/gc/card.png')
    print('avisos:',p.errs+p2.errs);print(sum(R),'de',len(R),'passaram');await b.close()
asyncio.run(main())
