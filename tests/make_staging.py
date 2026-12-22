#!/usr/bin/env python3
"""Gera a versão de teste em teste/index.html a partir de um index.html.

Uso: python3 tests/make_staging.py [arquivo_fonte]   (padrão: index.html)

A versão de teste:
- abre em https://integra-aba.github.io/teste/
- não conecta no Supabase (nenhuma conta, nada vai para a nuvem)
- guarda tudo separado do app de verdade (outro banco no navegador e outras chaves)
- já vem com pacientes, agenda e relatórios de exemplo
- mostra uma faixa amarela avisando que é teste
"""
import os, sys, json, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(R, 'index.html')
h = open(src, encoding='utf-8').read()
seed = open(os.path.join(R, 'tests', 'seed.js'), encoding='utf-8').read().replace('Kauane Dias', 'Ana Exemplo').replace('ABA Intervenções', 'Clínica Exemplo')
ver = re.search(r'const APP_VER=(\d+)', h).group(1)

SHIM = r"""<script>
/* VERSÃO DE TESTE: dados isolados do app de verdade */
(()=>{const P='tst_',S=Storage.prototype,g=S.getItem,s=S.setItem,r=S.removeItem,k=S.key;
  S.getItem=function(x){return g.call(this,P+x)};S.setItem=function(x,v){return s.call(this,P+x,v)};S.removeItem=function(x){return r.call(this,P+x)};
  const o=indexedDB.open.bind(indexedDB);indexedDB.open=(n,v)=>o(n+'-teste',v);
  localStorage.setItem('iaba_test','1');localStorage.setItem('iaba_welcomed','1');localStorage.setItem('iaba_tour','done')})();
</script>"""
BANNER = """<div id="tstBar" style="position:fixed;left:0;right:0;bottom:0;z-index:99999;background:#FACC15;color:#1F2937;font:600 13px/1.3 system-ui,sans-serif;text-align:center;padding:6px 10px;box-shadow:0 -2px 8px rgba(0,0,0,.15)">VERSÃO DE TESTE (__VER__) · dados de exemplo, nada vai para a sua conta · <a href="../" style="color:#1F2937">abrir o app de verdade</a></div>"""
SEED = "\n/* dados de exemplo da versão de teste */\nsetTimeout(()=>{try{if(!localStorage.getItem('iaba_seeded')){" + seed + "\nlocalStorage.setItem('iaba_seeded','1');render()}}catch(e){console.warn('seed',e)}},800);\n"

h = h.replace('<head>', '<head>\n<base href="../">\n<meta name="robots" content="noindex">\n' + SHIM, 1)
h = h.replace('<title>Integra ABA</title>', '<title>Integra ABA (teste)</title>', 1)
h = re.sub(r"const SB_URL='[^']*'", "const SB_URL=''", h, count=1)
h = h.replace('</body>', BANNER.replace('__VER__', 'v' + ver) + '\n</body>', 1)
h = re.sub(r'href=(\\?")(sobre|privacidade|termos)\.html', r'href=\1teste/\2.html', h)
i = h.rindex('</script>')
h = h[:i] + SEED + h[i:]
os.makedirs(os.path.join(R, 'teste'), exist_ok=True)
open(os.path.join(R, 'teste', 'index.html'), 'w', encoding='utf-8').write(h)
json.dump({'v': int(ver), 'fonte': os.path.basename(src)}, open(os.path.join(R, 'teste', 'info.json'), 'w'))
print('teste/index.html gerado, versão', ver)

for f in ('sobre.html', 'privacidade.html', 'termos.html'):  # páginas públicas, com os links ajustados para /teste/
    x = os.path.join(os.path.dirname(os.path.abspath(src)), f)
    if os.path.exists(x):
        t = open(x, encoding='utf-8').read().replace('<head>', '<head><meta name="robots" content="noindex">', 1).replace('src="logo.svg"', 'src="../logo.svg"').replace('href="icon-192.png"', 'href="../icon-192.png"')
        open(os.path.join(R, 'teste', f), 'w', encoding='utf-8').write(t)
