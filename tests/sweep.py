import asyncio,json,sys,os
D=os.path.dirname(os.path.abspath(__file__));OUT=os.environ.get('SWEEP_OUT','/tmp/sweep');os.makedirs(OUT,exist_ok=True)
from playwright.async_api import async_playwright
U=os.environ.get('SWEEP_URL','http://localhost:8765/index.html')
THEMES=['puzzle','aba','natal','noel','neon','sombrioazul','palco','pastel','sobrio','escuro']
VIEWS=['inicio','agenda','tarefas','pacientes','frequencia','supervisao','relatorios','estudar','caderno','slides','graficos','config']
VPS=[('desk',1280,800),('tab',960,600),('mob',412,860)]
SEED=open(D+'/seed.js').read()
CHECK=r'''()=>{const out=[];const W=document.documentElement.clientWidth;
 if(document.documentElement.scrollWidth>W+2)out.push('overflow-x página: '+document.documentElement.scrollWidth+'>'+W);
 const lum=c=>{const m=c.match(/[\d.]+/g);if(!m)return null;const[r,g,b,a=1]=m.map(Number);const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return{L:.2126*f(r)+.7152*f(g)+.0722*f(b),a}};
 const bgOf=el=>{let e=el;while(e&&e!==document.documentElement){const cs=getComputedStyle(e);if(cs.backgroundImage&&cs.backgroundImage!=='none'&&!/gradient/.test(cs.backgroundImage))return null;const l=lum(cs.backgroundColor);if(l&&l.a>.85)return l;e=e.parentElement}return lum(getComputedStyle(document.body).backgroundColor)};
 const seen=new Set();
 for(const el of document.querySelectorAll('#main *,#side *,#modal.on *')){if(!el.childNodes.length)continue;const tn=[...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim().length>1);if(!tn)continue;
   const r=el.getBoundingClientRect();if(r.width<2||r.height<2||r.bottom<0||r.top>innerHeight*3)continue;const cs=getComputedStyle(el);if(cs.visibility==='hidden'||+cs.opacity<.2)continue;
   if(cs.webkitTextFillColor==='rgba(0, 0, 0, 0)'||cs.color==='rgba(0, 0, 0, 0)')continue;
   const fg=lum(cs.color),bg=bgOf(el);if(!fg||!bg)continue;const ratio=(Math.max(fg.L,bg.L)+.05)/(Math.min(fg.L,bg.L)+.05);
   if(ratio<2.6){const t=el.textContent.trim().slice(0,40);const k=t+'|'+ratio.toFixed(1);if(!seen.has(k)){seen.add(k);out.push('contraste '+ratio.toFixed(2)+': "'+t+'" <'+el.tagName.toLowerCase()+' class="'+(el.className.baseVal??el.className)+'">')}}
   if(el.scrollWidth>el.clientWidth+4&&cs.overflowX==='visible'&&!/nowrap/.test(cs.whiteSpace)&&el.clientWidth>0&&!['svg','path'].includes(el.tagName.toLowerCase())){const t=el.textContent.trim().slice(0,30);out.push('estouro horizontal: "'+t+'" <'+el.tagName.toLowerCase()+' class="'+el.className+'">')}}
 return out.slice(0,40)}'''
async def main():
  only=sys.argv[1:]
  res={}
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':'/usr/bin/google-chrome'} if os.path.exists('/usr/bin/google-chrome') else {}),args=['--no-sandbox'])
    for vp,w,hh in VPS:
      c=await b.new_context(viewport={'width':w,'height':hh});await c.add_init_script("localStorage.setItem('iaba_welcomed','1');localStorage.setItem('iaba_tips','off');localStorage.setItem('iaba_test','1');localStorage.setItem('iaba_tour','done')")
      pg=await c.new_page();errs=[]
      pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
      pg.on('console',lambda m:errs.append('console: '+m.text[:200]) if m.type=='error' and 'net::' not in m.text and 'Failed to load' not in m.text else None)
      await pg.goto(U);await pg.wait_for_timeout(800);await pg.evaluate(SEED);await pg.wait_for_timeout(300)
      for th in THEMES:
        if only and th not in only:continue
        await pg.evaluate(f"setTheme({{id:'{th}',ac:'',dark:null}})")
        for v in VIEWS:
          errs.clear()
          await pg.evaluate(f"go('{v}');render()");await pg.wait_for_timeout(250)
          issues=await pg.evaluate(CHECK)
          if errs or issues:res[f'{vp}|{th}|{v}']=errs[:]+issues
          if th in('puzzle','noel','neon') and vp!='tab':await pg.screenshot(path=f'{OUT}/{vp}_{th}_{v}.png',full_page=False)
        for extra in ["lsS('iaba_agmode','semana');lsS('iaba_agcolor','paciente');go('agenda');render()","lsS('iaba_agmode','dia');render()","lsS('iaba_agmode','mes');lsS('iaba_agcolor','tipo');go('pacientes','sp1')","go('relatorios',all('report')[0].id)","go('supervisao',all('superv')[0].id)","patientModal(get('sp1'))","eventModal(null,{kind:'supervisao'})","newReportModal()","supportModal()","suggestModal()","atsModal()"]:
          errs.clear()
          try:
            await pg.evaluate("closeModal&&closeModal()");await pg.evaluate(extra);await pg.wait_for_timeout(300)
            issues=await pg.evaluate(CHECK)
          except Exception as e:issues=['EXC '+str(e)[:150]]
          if errs or issues:res[f'{vp}|{th}|{extra[:28]}']=errs[:]+issues
          if th in('noel','neon') and vp=='mob':await pg.screenshot(path=f'{OUT}/{vp}_{th}_x{extra[:8].replace("(","").replace("\x27","")}.png')
        await pg.evaluate("closeModal&&closeModal()")
      await c.close()
    await b.close()
  json.dump(res,open(OUT+'/result.json','w'),ensure_ascii=False,indent=1)
  print(len(res),'telas com problemas')
asyncio.run(main())
