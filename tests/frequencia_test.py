"""Testa a frequência do mês em planilha (.xlsx), de todos e de um paciente. Precisa de: pip install openpyxl
Uso: python3 -m http.server 8765 (na raiz) e python3 tests/frequencia_test.py [celular|tablet|pc]"""
import asyncio,datetime as dt,os,sys
import openpyxl
from playwright.async_api import async_playwright
from android_test import LAY
U=os.environ.get('SWEEP_URL','http://localhost:8765/index.html');OUT='/tmp/frequencia';os.makedirs(OUT,exist_ok=True)
VPS=[('celular',360,740,True),('tablet',820,1180,True),('pc',1280,800,False)]
# dia fixo, para o teste dar o mesmo resultado em qualquer data: quarta, 16/09/2026
HOJE="2026-09-16T12:00:00-03:00"
DADOS="""(()=>{
 put({id:'a1',type:'at',nome:'Ana Exemplo'});put({id:'a2',type:'at',nome:'Bia Exemplo'});
 put({id:'p1',type:'patient',nome:'Érica Araújo',conv:'Unimed',cart:'00123',respl:'Rita',ativo:true});
 put({id:'p2',type:'patient',nome:'=1+1',ativo:true});
 put({id:'p3',type:'patient',nome:'Maria Eduarda dos Santos Oliveira Ferreira',conv:'Plano com nome bem comprido',ativo:true});
 put({id:'p4',type:'patient',nome:'Excluído',deleted:true});
 const ev=o=>put(Object.assign({type:'event',kind:'atendimento',title:'T',rep:'none',notes:'ANOTAÇÃO SIGILOSA'},o));
 ev({id:'e1',patient:'p1',date:'2026-09-01',start:'09:00',end:'10:30',rep:'weekly',ats:['a1','a2'],place:'Sala 1',st:{'2026-09-01':'realizado','2026-09-08':'falta'}});
 ev({id:'e2',patient:'p2',date:'2026-09-01',start:'08:00',end:'09:00',st:{'2026-09-01':'cancelado'}});
 ev({id:'e3',patient:'p3',date:'2026-09-02',allday:true,st:{'2026-09-02':'reposicao'}});
 ev({id:'e4',patient:'p3',date:'2026-09-30',start:'23:30',end:'23:59'});
 ev({id:'e5',patient:'p1',date:'2026-09-03',kind:'reuniao'});
 ev({id:'e6',patient:'p4',date:'2026-09-03'});
 ev({id:'e7',patient:'p1',date:'2026-08-31',start:'07:00',st:{'2026-08-31':'realizado'}});
})()"""
async def run(b,name,w,h,touch):
    bad=[];n=0;errs=[]
    def ok(t,c,x=''):
        nonlocal n;n+=1
        if not c:bad.append(f'{t} {str(x)[:400]}')
    c=await b.new_context(viewport={'width':w,'height':h},has_touch=touch,is_mobile=touch,locale='pt-BR',timezone_id='America/Sao_Paulo',accept_downloads=True,service_workers='block')
    await c.add_init_script("localStorage.setItem('iaba_tips','off');localStorage.setItem('iaba_test','1');localStorage.setItem('iaba_welcomed','1');localStorage.setItem('iaba_tour','done');localStorage.setItem('iaba_seenver','999')")
    p=await c.new_page();p.set_default_timeout(8000);p.on('pageerror',lambda e:errs.append(str(e)[:200]));J=p.evaluate
    await p.clock.set_fixed_time(dt.datetime.fromisoformat(HOJE))
    await p.goto(U);await p.wait_for_timeout(900)
    async def shot(k):
        await J("$('#toasts').innerHTML=''")
        for dk in (False,True):
            await J(f"setTheme({{id:'{'escuro' if dk else 'puzzle'}',ac:'',dark:null}})");await p.wait_for_timeout(200);l=await J(LAY);ok(f'{k} cabe na tela',not l,l)
            await p.screenshot(path=f"{OUT}/{name}_{k}_{'escuro' if dk else 'claro'}.png")
        await J("setTheme({id:'puzzle',ac:'',dark:null})")
    async def baixa(sel):
        async with p.expect_download() as d:await p.locator(sel).click()
        d=await d.value;f=f'{OUT}/{name}_{d.suggested_filename}';await d.save_as(f);wb=openpyxl.load_workbook(f)
        return d.suggested_filename,wb,[[list(r) for r in s.iter_rows(values_only=True)] for s in wb]
    await J("go('frequencia');render()");ok('conta nova: sem botão de planilha',await p.locator('#fqXl').count()==0);await shot('vazio')
    await J(DADOS);await J("render()");await shot('mes')
    # falha ao carregar o gerador: avisa e deixa tentar de novo
    await p.route('**/xlsx.mini.min.js',lambda r:r.abort());await p.click('#fqXl');await p.wait_for_timeout(400);ok('sem o gerador: avisa','Não consegui' in await J("[...document.querySelectorAll('.toast')].pop()?.textContent||''") and await p.locator('#fqXl').is_enabled());await p.unroute('**/xlsx.mini.min.js')
    f,wb,(R,A)=await baixa('#fqXl')
    ok('nome do arquivo',f=='frequencia-2026-09.xlsx',f);ok('abas',wb.sheetnames==['Resumo 09-2026','Atendimentos 09-2026'],wb.sheetnames)
    L={r[0]:r[1:] for r in R[1:]}
    ok('resumo: pacientes na ordem da tela',[r[0] for r in R]==['Paciente']+await J("[...document.querySelectorAll('.fqpn')].map(x=>x.textContent)")+['Total'],R)
    ok('resumo: Érica',L['Érica Araújo']==['Unimed','00123','Rita',1,1,0,0,1,2,.5],L)
    ok('resumo: só cancelado não tem presença',L['=1+1'][3:]==[0,0,1,0,0,0,None],L);ok('nome que parece fórmula fica como texto',all(c.data_type!='f' for s in wb for r in s for c in r))
    ok('resumo: reposição conta como presença',L['Maria Eduarda dos Santos Oliveira Ferreira'][3:]==[0,0,0,1,0,1,1],L)
    T=L['Total'];ok('resumo: total',T[3:9]==[1,1,1,1,1,3] and abs(T[9]-2/3)<1e-9,T)
    ok('resumo bate com a tela',await J("[...document.querySelectorAll('.fqn')].map(x=>x.textContent)")==['1','1','1','1','67%'])
    ok('lista: cabeçalho e ordem',A[0]==['Data','Dia','Início','Fim','Paciente','Convênio','Situação','AT','Local'] and [(r[0].strftime('%d/%m'),r[4][:2],r[6]) for r in A[1:]]==[('01/09','=1','Cancelado'),('01/09','Ér','Realizado'),('02/09','Ma','Reposição'),('08/09','Ér','Falta'),('15/09','Ér','Sem marcação'),('22/09','Ér','Agendado'),('29/09','Ér','Agendado'),('30/09','Ma','Agendado')],A)
    ok('lista: dia, horário, AT e local',A[2][1:4]==['Ter',dt.time(9),dt.time(10,30)] and A[2][7:]==['Ana Exemplo, Bia Exemplo','Sala 1'],A[2]);ok('lista: dia todo sem horário',A[3][2:4]==[None,None],A[3]);ok('lista: fim do dia',A[8][2:4]==[dt.time(23,30),dt.time(23,59)],A[8])
    s=wb.worksheets[1];F=(s['A2'].number_format,s['C2'].number_format,wb.worksheets[0]['K3'].number_format);ok('formatos do Excel',F==('dd/mm/yyyy','hh:mm','0%'),F);ok('filtro na lista',s.auto_filter.ref=='A1:I9',s.auto_filter.ref)
    ok('anotações não vão para a planilha','SIGILOSA' not in str(R)+str(A));ok('avisa que tem dados de pacientes','dados de pacientes' in await J("[...document.querySelectorAll('.toast')].pop().textContent"));ok('botão volta a funcionar',await p.locator('#fqXl').is_enabled())
    f,wb,(R,A)=await baixa('[data-fx=p1]');ok('um paciente: nome do arquivo',f=='frequencia-2026-09-erica-araujo.xlsx',f);ok('um paciente: só os dados dele',[r[0] for r in R]==['Paciente','Érica Araújo'] and {r[4] for r in A[1:]}=={'Érica Araújo'} and len(A)==6,(R,A))
    await p.click('#fqP');f,wb,(R,A)=await baixa('#fqXl');ok('mês anterior',f=='frequencia-2026-08.xlsx' and len(A)==2 and A[1][0]==dt.datetime(2026,8,31) and A[1][3] is None,(f,A));await p.click('#fqN')
    await c.close();ok('sem erro de programação',not errs,errs[:4]);return name,n,bad
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(**({'executable_path':'/usr/bin/google-chrome'} if os.path.exists('/usr/bin/google-chrome') else {}),args=['--no-sandbox']);f=0
        for r in await asyncio.gather(*[run(b,*v) for v in VPS if not sys.argv[1:] or v[0] in sys.argv[1:]],return_exceptions=True):
            if isinstance(r,Exception):print('EXC',str(r)[:900]);f=1;continue
            print(f'{r[0]}: {r[1]-len(r[2])}/{r[1]}');[print('  -',x) for x in r[2]];f|=bool(r[2])
        await b.close();sys.exit(f)
if __name__=='__main__':asyncio.run(main())
