# -*- coding: utf-8 -*-
"""
🧹 LIBERAR ESPAÇO — celular do Maikon (roda no Termux). 04/12.

Você escolhe o que apaga. Ela só MARCA SOZINHA o que é lixo certo:
  • instaladores VELHOS que o Claude mandou (fica só a versão mais nova de cada um);
  • cópias " (1)", " (2)" dos instaladores;
  • arquivos REPETIDOS de verdade (conteúdo igual, byte por byte) — fica 1, saem as cópias.
Fotos e vídeos só vêm marcados se forem cópia igualzinha de outro que fica.
Nada é apagado sem você escrever APAGAR.

Como usar no Termux:
  1) só da primeira vez:  termux-setup-storage   (aceite a permissão)
  2) python ~/liberar.py
  3) abra no navegador:   http://127.0.0.1:8765
Para fechar: Ctrl+C
"""
import os, re, sys, json, time, hashlib, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PORTA = int(os.environ.get('PORTA', '8765'))
def achar_base():
    for c in (os.environ.get('BASE'), '/storage/emulated/0', os.path.expanduser('~/storage/shared')):
        if c and os.path.isdir(c) and os.access(c, os.R_OK):
            return os.path.realpath(c)
    return None
BASE = achar_base()
PULAR = ('Android/data', 'Android/obb', 'lost+found')
TIPOS = [('videos', '🎬 Vídeos', 'mp4 mkv 3gp mov avi webm m4v'), ('fotos', '📷 Fotos', 'jpg jpeg png webp heic heif gif bmp'),
         ('audios', '🎙 Áudios', 'opus mp3 m4a aac ogg wav amr flac'), ('docs', '📄 PDFs e documentos', 'pdf doc docx odt xls xlsx ppt pptx txt'),
         ('zips', '🗜 Zip, APK e compactados', 'zip rar 7z tar gz apk apks xapk'), ('codigo', '💻 HTML e códigos', 'html htm js json css py md')]
EXT = {e: k for k, _, es in TIPOS for e in es.split()}
NOME = {k: n for k, n, _ in TIPOS}
INST = re.compile(r'^(Instalador-.+?)-(\d[\w-]*?)(?: ?\(\d+\))?\.html?$', re.I)

ESTADO = {'fase': 'parado', 'lidos': 0, 'msg': '', 'res': None}
TRAVA = threading.Lock()

def humano(n):
    for u in ('B', 'KB', 'MB', 'GB'):
        if n < 1024 or u == 'GB':
            return (f'{n:.0f} {u}' if u in ('B', 'KB') else f'{n:.1f} {u}').replace('.', ',')
        n /= 1024

def tipo(nome):
    if INST.match(nome): return 'inst'
    return EXT.get(nome.rsplit('.', 1)[-1].lower(), 'outros') if '.' in nome else 'outros'

def hash_arq(c, inteiro):
    h = hashlib.sha1()
    with open(c, 'rb') as f:
        if inteiro:
            for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
        else:
            h.update(f.read(1 << 20)); f.seek(max(0, os.path.getsize(c) - (1 << 20))); h.update(f.read(1 << 20))
    return h.hexdigest()

def examinar():
    t0 = time.time(); arqs = []; pastas = {}
    for raiz, dirs, nomes in os.walk(BASE):
        rel_r = os.path.relpath(raiz, BASE)
        dirs[:] = [d for d in dirs if not any(os.path.join(rel_r, d).replace('./', '').startswith(p) for p in PULAR) and not d.startswith('.thumbnails_')]
        for n in nomes:
            c = os.path.join(raiz, n)
            try:
                st = os.lstat(c)
                if not os.path.isfile(c) or os.path.islink(c): continue
            except OSError: continue
            rel = os.path.relpath(c, BASE)
            arqs.append({'p': rel, 'n': st.st_size, 'm': st.st_mtime, 't': tipo(n)})
            top = rel.split(os.sep)[0] if os.sep in rel else '(arquivos soltos)'
            pastas[top] = pastas.get(top, 0) + st.st_size
            ESTADO['lidos'] = len(arqs)
    sug = {}
    # 1) instaladores: fica o mais novo de cada nome
    grupos = {}
    for a in arqs:
        m = INST.match(os.path.basename(a['p']))
        if m: grupos.setdefault(m.group(1).lower(), []).append(a)
    ver = lambda a: INST.match(os.path.basename(a['p'])).group(2).lower()
    for g in grupos.values():
        g.sort(key=lambda a: -a['m'])
        v = ver(g[0]); fica = min((a for a in g if ver(a) == v), key=lambda a: ('(' in os.path.basename(a['p']), -a['m']))
        for a in g:
            if a is not fica: sug[a['p']] = ('cópia repetida' if ver(a) == v else 'instalador velho') + ' (fica ' + os.path.basename(fica['p']) + ')'
    # 2) repetidos de verdade (mesmo tamanho → mesmo começo/fim → mesmo conteúdo inteiro)
    ESTADO['msg'] = 'procurando repetidos…'
    por_tam = {}
    for a in arqs:
        if a['n'] >= 100 * 1024 and a['p'] not in sug: por_tam.setdefault(a['n'], []).append(a)
    for tam, g in por_tam.items():
        if len(g) < 2: continue
        rap = {}
        for a in g:
            try: rap.setdefault(hash_arq(os.path.join(BASE, a['p']), False), []).append(a)
            except OSError: pass
        for g2 in rap.values():
            if len(g2) < 2: continue
            cheio = {}
            for a in g2:
                try: cheio.setdefault(hash_arq(os.path.join(BASE, a['p']), True), []).append(a)
                except OSError: pass
            for g3 in cheio.values():
                if len(g3) < 2: continue
                g3.sort(key=lambda a: (('WhatsApp' in a['p']) - 0, a['p'].count(os.sep), a['m']))
                for a in g3[1:]: sug[a['p']] = 'cópia igual de ' + g3[0]['p']
    por_tipo = {}
    for a in arqs: por_tipo[a['t']] = por_tipo.get(a['t'], 0) + a['n']
    maiores = sorted(arqs, key=lambda a: -a['n'])[:300]
    try: s = os.statvfs(BASE); livre, total = s.f_bavail * s.f_frsize, s.f_blocks * s.f_frsize
    except OSError: livre = total = 0
    return {'base': BASE, 'n': len(arqs), 'livre': livre, 'total': total, 'seg': round(time.time() - t0),
            'tipos': sorted(([NOME.get(k, '🧩 Instaladores do Claude' if k == 'inst' else '📦 Outros'), v] for k, v in por_tipo.items()), key=lambda x: -x[1]),
            'pastas': sorted(pastas.items(), key=lambda x: -x[1])[:40],
            'sugeridos': [{'p': p, 'n': next(a['n'] for a in arqs if a['p'] == p), 'por': r} for p, r in sorted(sug.items())],
            'maiores': [{'p': a['p'], 'n': a['n'], 't': a['t'], 'm': a['m']} for a in maiores]}

def rodar():
    with TRAVA:
        ESTADO.update(fase='lendo', lidos=0, msg='lendo o celular…', res=None)
        try: ESTADO['res'] = examinar(); ESTADO['fase'] = 'pronto'; ESTADO['msg'] = ''
        except Exception as e: ESTADO['fase'] = 'erro'; ESTADO['msg'] = str(e)

def apagar(lista):
    ok, falhou, liberou = [], [], 0
    validos = {a['p'] for a in (ESTADO['res'] or {}).get('maiores', [])} | {a['p'] for a in (ESTADO['res'] or {}).get('sugeridos', [])}
    for rel in lista:
        c = os.path.realpath(os.path.join(BASE, rel))
        if rel not in validos or not c.startswith(BASE + os.sep) or not os.path.isfile(c):
            falhou.append(rel); continue
        try: n = os.path.getsize(c); os.remove(c); ok.append(rel); liberou += n
        except OSError: falhou.append(rel)
    return {'apagados': len(ok), 'falhou': falhou, 'liberou': liberou}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def responder(self, cod, obj, tipo='application/json'):
        b = obj.encode('utf-8') if isinstance(obj, str) else json.dumps(obj).encode('utf-8')
        self.send_response(cod); self.send_header('Content-Type', tipo + '; charset=utf-8'); self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == '/' or self.path.startswith('/?'): return self.responder(200, HTML, 'text/html')
        if self.path == '/estado':
            e = dict(ESTADO); e['res'] = None; e['tem'] = ESTADO['res'] is not None; return self.responder(200, e)
        if self.path == '/resultado': return self.responder(200, ESTADO['res'] or {})
        self.responder(404, {'erro': 'não achei'})
    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0)
        try: d = json.loads(self.rfile.read(n) or b'{}')
        except ValueError: d = {}
        if self.headers.get('Origin') not in (None, f'http://127.0.0.1:{PORTA}', f'http://localhost:{PORTA}'): return self.responder(403, {'erro': 'origem'})
        if self.path == '/examinar':
            if ESTADO['fase'] != 'lendo': threading.Thread(target=rodar, daemon=True).start()
            return self.responder(200, {'ok': True})
        if self.path == '/apagar':
            if d.get('palavra') != 'APAGAR': return self.responder(400, {'erro': 'Escreva APAGAR para confirmar.'})
            r = apagar(d.get('lista') or []); ESTADO.update(fase='lendo', msg='lendo de novo…'); threading.Thread(target=rodar, daemon=True).start(); return self.responder(200, r)
        self.responder(404, {'erro': 'não achei'})

HTML = r'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Liberar espaço</title>
<style>
:root{color-scheme:light dark;--bg:light-dark(#fff,#15171a);--ink:light-dark(#16181b,#eceef1);--mut:light-dark(#5b6168,#a3a9b1);--line:light-dark(#d6dae0,#30343a);--pan:light-dark(#f4f6f8,#1d2024);--acc:light-dark(#1d4ed8,#7aa2ff);--ruim:light-dark(#b42318,#ff8a80);--ok:light-dark(#0a7a3d,#5fd08f)}
*{box-sizing:border-box;min-width:0}
html,body{overscroll-behavior:none}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif}
.w{max-width:860px;margin:0 auto;padding:14px 16px 130px}
h1{font-size:26px;margin:0 0 4px}h2{font-size:18px;margin:20px 0 6px}
.mut{color:var(--mut);font-size:14px}
.cx{border:1px solid var(--line);background:var(--pan);border-radius:10px;padding:8px 10px;margin:6px 0}
.lin{display:flex;gap:8px;align-items:flex-start;padding:7px 0;border-bottom:1px solid var(--line)}.lin:last-child{border-bottom:0}
.lin span{flex:1;overflow-wrap:anywhere;font-size:14px}.lin small{white-space:nowrap;font-size:13px;color:var(--mut)}
.lin input{width:22px;height:22px;flex:0 0 auto}
.barra{height:10px;border-radius:5px;background:var(--acc)}
.bt{min-height:46px;padding:6px 14px;border:1px solid var(--line);background:var(--pan);color:var(--ink);border-radius:10px;font:inherit;cursor:pointer}
.bt.f{background:var(--ruim);border-color:var(--ruim);color:#fff;font-weight:700}
.abas{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px}.abas .bt[aria-pressed=true]{background:var(--acc);color:#fff;border-color:var(--acc)}
.rodape{position:fixed;left:0;right:0;bottom:0;background:var(--bg);border-top:1px solid var(--line);padding:10px 16px calc(10px + env(safe-area-inset-bottom))}
.rodape div{max-width:860px;margin:0 auto;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
#sel{flex:1 1 12em;font-size:14px}
input[type=text]{font:16px system-ui;padding:10px;border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--ink);width:8.5em}
.grande{font-size:30px;font-weight:800}
</style></head><body><div class="w">
<h1>🧹 Liberar espaço no celular</h1>
<p class="mut">Você escolhe o que sai. Só vem marcado sozinho o que é lixo certo: <b>instaladores velhos</b> (fica o mais novo de cada) e <b>cópias iguais</b> (fica 1). Fotos e vídeos só vêm marcados quando são <b>cópia igualzinha</b> de outro que fica (ex.: o mesmo vídeo no WhatsApp e na Câmera).</p>
<div class="cx" id="topo"><span class="mut">Lendo o celular…</span></div>
<div id="corpo" hidden>
<h2>Onde está o espaço</h2><div class="cx" id="tipos"></div>
<div class="abas"><button class="bt" data-aba="sug" aria-pressed="true">🧹 Lixo certo</button><button class="bt" data-aba="mai">📏 Maiores arquivos</button><button class="bt" data-aba="pas">📁 Maiores pastas</button></div>
<div id="aba-sug"><p class="mut">Marcados para sair. Desmarque o que quiser manter.</p><div class="cx" id="sug"></div></div>
<div id="aba-mai" hidden><p class="mut">Os 300 maiores arquivos. Nada vem marcado: marque você.</p><div class="cx" id="mai"></div></div>
<div id="aba-pas" hidden><p class="mut">Só para você ver. Para apagar, use as outras abas.</p><div class="cx" id="pas"></div></div>
</div></div>
<div class="rodape" id="rod" hidden><div><span id="sel"></span><input type="text" id="pal" placeholder="APAGAR" autocapitalize="characters" autocomplete="off"><button class="bt f" id="apag">🗑 Apagar</button></div></div>
<script>
{
const $=i=>document.getElementById(i);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const h=n=>{for(const u of['B','KB','MB','GB']){if(n<1024||u==='GB')return(u==='B'||u==='KB'?Math.round(n):n.toFixed(1)).toString().replace('.',',')+' '+u;n/=1024}};
let R=null,ULT='';const marc=new Map();
async function post(u,d){const r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d||{})});return r.json()}
async function esperar(){
  for(;;){const e=await (await fetch('/estado')).json();
    if(e.fase==='erro'){$('topo').innerHTML='<b style="color:var(--ruim)">⚠ '+esc(e.msg)+'</b>';return}
    if(e.fase==='pronto'&&e.tem)break;
    $('topo').innerHTML='<span class="mut">⏳ '+esc(e.msg||'lendo…')+' '+e.lidos.toLocaleString('pt-BR')+' arquivos lidos</span>';
    await new Promise(r=>setTimeout(r,800))}
  R=await (await fetch('/resultado')).json();pintar()}
function linha(a,ck,extra){return '<label class="lin"><input type="checkbox" data-p="'+esc(a.p)+'" data-n="'+a.n+'"'+(ck?' checked':'')+'><span>'+esc(a.p)+(extra?'<br><small style="white-space:normal">'+esc(extra)+'</small>':'')+'</span><small>'+h(a.n)+'</small></label>'}
function pintar(){
  marc.clear();R.sugeridos.forEach(a=>marc.set(a.p,a.n));
  const usado=R.total-R.livre;
  $('topo').innerHTML=ULT+'<div class="grande">'+h(R.livre)+' livres</div><div class="mut">de '+h(R.total)+' · li '+R.n.toLocaleString('pt-BR')+' arquivos em '+R.seg+' s</div>';
  const mx=Math.max(1,...R.tipos.map(t=>t[1]));
  $('tipos').innerHTML=R.tipos.map(([n,v])=>'<div class="lin" style="display:block"><div style="display:flex;justify-content:space-between;gap:8px"><span>'+esc(n)+'</span><small>'+h(v)+'</small></div><div class="barra" style="width:'+Math.max(1,v/mx*100)+'%"></div></div>').join('');
  const tsug=R.sugeridos.reduce((a,x)=>a+x.n,0);
  $('sug').innerHTML=R.sugeridos.length?'<p class="mut" style="margin:4px 0">'+R.sugeridos.length+' arquivo(s) · '+h(tsug)+'</p>'+R.sugeridos.map(a=>linha(a,true,a.por)).join(''):'<p class="mut">Nenhum lixo certo encontrado. Veja os 📏 maiores arquivos.</p>';
  $('mai').innerHTML=R.maiores.map(a=>linha(a,marc.has(a.p),new Date(a.m*1000).toLocaleDateString('pt-BR'))).join('');
  $('pas').innerHTML=R.pastas.map(([n,v])=>'<div class="lin"><span>'+esc(n)+'</span><small>'+h(v)+'</small></div>').join('');
  $('corpo').hidden=false;$('rod').hidden=false;total()}
function total(){let n=0;marc.forEach(v=>n+=v);$('sel').textContent='Marcados: '+marc.size+' ('+h(n)+')';document.querySelectorAll('[data-p]').forEach(c=>c.checked=marc.has(c.dataset.p))}
document.addEventListener('change',e=>{const c=e.target.closest('[data-p]');if(!c)return;c.checked?marc.set(c.dataset.p,+c.dataset.n):marc.delete(c.dataset.p);total()});
document.querySelectorAll('[data-aba]').forEach(b=>b.onclick=()=>{document.querySelectorAll('[data-aba]').forEach(x=>x.setAttribute('aria-pressed',x===b));['sug','mai','pas'].forEach(k=>$('aba-'+k).hidden=k!==b.dataset.aba)});
$('apag').onclick=async()=>{
  if(!marc.size)return alertar('Nada marcado.');
  if($('pal').value.trim().toUpperCase()!=='APAGAR')return alertar('Escreva APAGAR na caixinha para confirmar.');
  $('apag').disabled=true;$('sel').textContent='Apagando…';
  const r=await post('/apagar',{palavra:'APAGAR',lista:[...marc.keys()]});
  $('apag').disabled=false;$('pal').value='';
  if(r.erro)return alertar(r.erro);
  ULT='<b style="color:var(--ok)">✅ Apaguei '+r.apagados+' arquivo(s) e liberei '+h(r.liberou)+'.</b><br>';$('topo').innerHTML=ULT+(r.falhou.length?'<br><span class="mut">Não consegui: '+r.falhou.length+'</span>':'')+'<br><span class="mut">Lendo de novo…</span>';
  $('corpo').hidden=true;$('rod').hidden=true;setTimeout(esperar,1200)};
function alertar(t){$('sel').textContent='⚠ '+t}
esperar();
}
</script></body></html>
'''

def main():
    if not BASE:
        print('\n⚠ Não consegui ler o armazenamento do celular.\n   Rode primeiro:  termux-setup-storage   (e aceite a permissão), depois rode de novo.\n'); sys.exit(1)
    print('\n🧹 LIBERAR ESPAÇO — lendo: ' + BASE)
    print('   Abra no navegador:  http://127.0.0.1:%d' % PORTA)
    print('   Nada é apagado sem você escrever APAGAR. Para fechar: Ctrl+C\n')
    threading.Thread(target=rodar, daemon=True).start()
    try: ThreadingHTTPServer(('127.0.0.1', PORTA), H).serve_forever()
    except KeyboardInterrupt: print('\nFechado.')

if __name__ == '__main__':
    main()
