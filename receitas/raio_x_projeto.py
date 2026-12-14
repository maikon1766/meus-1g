# arquivo: raio_x_projeto.py
# 🔎 Raio-X do projeto (rotas, pontes, plano) — Escolha o .zip da Replit: mostra as telas, o que o app chama no servidor, o que está quebrado, as "pontes" para IA, modelos antigos e se o PLANO/manual da Replit confere com o código. Gera RAIO-X.md para levar à IA.
# Feito para o AI Studio / Mini SK (▶ Rodar). Funciona sem IA.
import os, sys, shutil, subprocess, time
WIN = os.name == "nt"
try: sys.stdout.reconfigure(errors="replace"); sys.stderr.reconfigure(errors="replace")
except Exception: pass
CASA = os.path.expanduser("~")
DOWN = os.environ.get("SK_DOWN") or next((p for p in [os.path.join(CASA, "Downloads"), os.path.join(CASA, "storage", "downloads"), "/sdcard/Download"] if os.path.isdir(p)), CASA)
def escolher(titulo, tipos=None, varios=False, pasta=False):
    """Abre a janelinha do Windows para escolher. No AI Studio do celular, usa os arquivos que você escolheu antes de rodar."""
    e = os.environ.get("SK_ESCOLHIDOS")
    if e:
        import json as _j
        l = _j.loads(e)
        if pasta: return os.path.dirname(l[0]) if l else None
        if tipos and l:
            pats = [p.lower() for t in tipos for p in t[1].split()]
            l2 = [x for x in l if "*.*" in pats or (os.path.splitext(x)[1] and ("*" + os.path.splitext(x)[1].lower()) in pats)]
            if l2: l = l2
            else: return [] if varios else None
        return l if varios else (l[0] if l else None)
    try:
        import tkinter as tk
        from tkinter import filedialog
        r = tk.Tk(); r.withdraw(); r.attributes("-topmost", True)
        if pasta: v = filedialog.askdirectory(title=titulo, initialdir=DOWN)
        elif varios: v = list(filedialog.askopenfilenames(title=titulo, initialdir=DOWN, filetypes=tipos or [("Todos", "*.*")]))
        else: v = filedialog.askopenfilename(title=titulo, initialdir=DOWN, filetypes=tipos or [("Todos", "*.*")])
        r.destroy()
        return v or None
    except Exception:
        return None
def abrir_pasta(p):
    try:
        if WIN: os.startfile(p)
        elif shutil.which("termux-open"): subprocess.run(["termux-open", p])
    except Exception: pass
def garantir(pacote, modulo=None):
    try:
        return __import__(modulo or pacote)
    except ImportError:
        print("Instalando", pacote, "(só desta vez)...")
        subprocess.run([sys.executable, "-m", "pip", "install", "--user", "--quiet", pacote])
        return __import__(modulo or pacote)

import re, zipfile, glob
TEXTO = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".py", ".md", ".json", ".html", ".htm", ".txt", ".vue")
PULAR = re.compile(r"(^|/)(node_modules|dist|build|\.git|\.cache|\.next|coverage|attached_assets)(/|$)")
def pegar_projeto(titulo):
    """Escolhe o .zip (ou a pasta) do projeto. Devolve (nome, {caminho: texto}, pasta_ou_None)."""
    z = escolher(titulo + " — escolha o .zip (Cancelar = escolher pasta)", [("ZIP", "*.zip")])
    pasta = None
    if not z:
        pasta = escolher("Ou escolha a PASTA do projeto", pasta=True)
    if not z and not pasta:
        zs = sorted(glob.glob(os.path.join(DOWN, "*.zip")), key=os.path.getmtime)
        if not zs: print("Não achei .zip em", DOWN); print("PRONTO"); sys.exit()
        z = zs[-1]; print("Usei o .zip mais novo:", z)
    arqs = {}
    if z:
        nome = os.path.splitext(os.path.basename(z))[0]
        with zipfile.ZipFile(z) as zz:
            ns = [n for n in zz.namelist() if not n.endswith("/")]
            raiz = ns[0].split("/")[0] + "/" if ns and all("/" in n and n.split("/")[0] == ns[0].split("/")[0] for n in ns) else ""
            for n in ns:
                c = n[len(raiz):]
                if c and c.lower().endswith(TEXTO) and not PULAR.search(c):
                    try: arqs[c] = zz.read(n).decode("utf-8", "replace")
                    except Exception: pass
    else:
        nome = os.path.basename(pasta.rstrip("/\\"))
        for r, ds, fs in os.walk(pasta):
            for f in fs:
                c = os.path.relpath(os.path.join(r, f), pasta).replace("\\", "/")
                if c.lower().endswith(TEXTO) and not PULAR.search(c):
                    try: arqs[c] = open(os.path.join(r, f), encoding="utf-8", errors="replace").read()
                    except Exception: pass
    print("Projeto:", nome, "-", len(arqs), "arquivo(s) de código/texto")
    return nome, arqs, (z or pasta)
def linha_de(texto, pos): return texto.count("\n", 0, pos) + 1

import json, html as H
nome, A, origem = pegar_projeto("Raio-X do projeto")
ehServ = lambda c: bool(re.search(r"(^|/)(server|api|backend|functions)/", c)) or c.startswith(("server.", "index.")) and not c.endswith((".tsx", ".jsx", ".md"))
cod = {c: t for c, t in A.items() if not c.endswith((".md", ".txt", ".json", ".html", ".htm"))}
# 1) telas (rotas do app)
telas = []
for c, t in cod.items():
    if ehServ(c): continue
    for m in re.finditer(r"""\bpath\s*[:=]\s*\{?\s*["'`](/[^"'`\s]*)["'`]""", t):
        if not m.group(1).startswith("/api"): telas.append((m.group(1), c, linha_de(t, m.start())))
# 2) chamadas do app ao servidor
RE_CH = [r"""fetch\(\s*[`'"](/[^`'"?]*)""", r"""apiRequest\(\s*["'`](?:GET|POST|PUT|PATCH|DELETE)["'`]\s*,\s*[`'"](/[^`'"?]*)""",
         r"""apiRequest\(\s*[`'"](/[^`'"?]*)""", r"""axios\.(?:get|post|put|patch|delete)\(\s*[`'"](/[^`'"?]*)""", r"""queryKey:\s*\[\s*[`'"](/api[^`'"?]*)"""]
chamadas = []
for c, t in cod.items():
    if ehServ(c): continue
    for r in RE_CH:
        for m in re.finditer(r, t): chamadas.append((m.group(1), c, linha_de(t, m.start())))
# 3) rotas do servidor e "pontes" (o servidor chama outro site)
servidor, pontes = [], []
for c, t in cod.items():
    defs = [(m.start(), m.group(1).upper(), m.group(2)) for m in re.finditer(r"""\b(?:app|router|server|api|r)\.(get|post|put|patch|delete|all)\(\s*["'`](/[^"'`]*)""", t)]
    defs += [(m.start(), "ROTA", m.group(1)) for m in re.finditer(r"""@\w+\.route\(\s*["'](/[^"']*)""", t)]
    for p, met, rota in defs: servidor.append((met, rota, c, linha_de(t, p)))
    for m in re.finditer(r"""https?://[A-Za-z0-9.\-]+(?::\d+)?(?:/[^\s"'`)<>]*)?""", t):
        url = m.group(0)
        if re.search(r"(localhost|127\.0\.0\.1|example\.com|w3\.org|schema\.org|github\.com/.+/(issues|blob))", url): continue
        if not re.search(r"(fetch|axios|request|https?\.get|post|url|endpoint|base)", t[max(0, m.start() - 160):m.start()], re.I): continue
        antes = [d for d in defs if d[0] < m.start()]
        dono = (antes[-1][1] + " " + antes[-1][2]) if antes else "(fora de rota)"
        pontes.append((dono, url[:90], c, linha_de(t, m.start())))
    for sdk, rot in [("@google/generative-ai", "Gemini (SDK ANTIGO)"), ("@google/genai", "Gemini (SDK novo)"), ("openai", "OpenAI"), ("@anthropic-ai/sdk", "Claude"), ("groq-sdk", "Groq")]:
        if re.search(r"""from\s+["']%s["']|require\(\s*["']%s["']""" % (re.escape(sdk), re.escape(sdk)), t):
            pontes.append(("SDK", rot, c, 1))
# 4) cruzar: chamada sem rota no servidor
def padrao(r): return re.compile("^" + re.sub(r"\\\$\\\{[^}]*\\\}|:[A-Za-z_]\w*|\\\*", "[^/]+", re.escape(r.rstrip("/") or "/")) + "/?$")
pads = [(padrao(r), r) for _, r, _, _ in servidor]
quebradas = [ch for ch in chamadas if ch[0].startswith("/api") and servidor and not any(p.match(re.sub(r"\$\{[^}]*\}", "x", ch[0]).rstrip("/") or "/") for p, _ in pads)]
usadas = set(r for _, r, _, _ in servidor if any(padrao(r).match(re.sub(r"\$\{[^}]*\}", "x", ch[0]).rstrip("/") or "/") for ch in chamadas))
sobrando = [s for s in servidor if s[1] not in usadas and s[1].startswith("/api")]
# 5) modelos de IA
modelos = []
for c, t in cod.items():
    for m in re.finditer(r"""(?<![\w@.-])((?:gemini|gpt|claude|llama|mixtral|deepseek|mistral)-[0-9a-z][\w.\-]*?)(?=[:"'`?/\s,)]|$)""", t):
        mo = m.group(1); velho = bool(re.match(r"gemini-(pro|1\.0|1\.5|2\.0|exp|ultra)", mo))
        modelos.append((mo, velho, c, linha_de(t, m.start())))
# 6) imports que apontam para arquivo que não existe
def existe(base):
    for e in ["", ".ts", ".tsx", ".js", ".jsx", "/index.ts", "/index.tsx", "/index.js"]:
        if base + e in A: return True
    return False
quebrados = []
for c, t in cod.items():
    for m in re.finditer(r"""(?:from|import)\s*\(?\s*["']([^"']+)["']""", t):
        esp = m.group(1); alvo = None
        if esp.startswith("."): alvo = os.path.normpath(os.path.join(os.path.dirname(c), esp)).replace("\\", "/")
        elif esp.startswith("@/"):
            alvo = next((b + esp[2:] for b in ["client/src/", "src/"] if existe(b + esp[2:])), "client/src/" + esp[2:])
        elif esp.startswith("@shared/"): alvo = "shared/" + esp[8:]
        if alvo and not re.search(r"\.(css|svg|png|jpe?g|webp|json)$", esp) and not existe(alvo):
            quebrados.append((esp, c, linha_de(t, m.start())))
# 7) conferir os planos/manuais da Replit
planos = []
todas_rotas = set(r for r, _, _ in telas) | set(r for _, r, _, _ in servidor)
for c, t in A.items():
    if not re.search(r"(plano|mapa|readme|manual|ligac|arquitet|replit)", c, re.I) or not c.lower().endswith((".md", ".txt")): continue
    vistos = set()
    for m in re.finditer(r"""`(/[\w\-/:.]*)`|`([\w\-./]+\.(?:tsx|ts|js|jsx|py))`""", t):
        item = m.group(1) or m.group(2)
        if item in vistos: continue
        vistos.add(item)
        if m.group(1):
            ok = any(padrao(r).match(re.sub(r":\w+", "x", item)) or r == item for r in todas_rotas) if todas_rotas else None
            planos.append((c, "rota", item, ok))
        else:
            ok = any(k == item or k.endswith("/" + item) for k in A)
            planos.append((c, "arquivo", item, ok))
# ---------- relatório ----------
md = ["# Raio-X do projeto: " + nome, "", "Feito pela receita Raio-X (sem IA). Leve este arquivo para a IA junto com o pedido.", ""]
def sec(t, linhas, vazio):
    md.append("## " + t); md.extend(linhas or ["- " + vazio]); md.append("")
sec("Telas do app (rotas)", ["- `%s` — %s:%d" % x for x in sorted(set(telas))], "nenhuma rota de tela achada")
sec("O app chama o servidor", ["- `%s` — %s:%d" % x for x in chamadas], "nenhuma chamada")
sec("Rotas que o servidor tem", ["- %s `%s` — %s:%d" % x for x in servidor], "não tem servidor (ou não achei)")
sec("❌ Chamadas SEM rota no servidor (vão dar erro)", ["- `%s` — %s:%d" % x for x in quebradas], "nenhuma ✅")
sec("Rotas do servidor que ninguém chama", ["- %s `%s` — %s:%d" % x for x in sobrando], "nenhuma")
sec("🌉 Pontes (o servidor chama outro site/IA)", ["- %s → %s — %s:%d" % x for x in pontes], "nenhuma")
sec("🤖 Modelos de IA no código", ["- `%s`%s — %s:%d" % (m, " ⚠️ ANTIGO" if v else "", c, l) for m, v, c, l in modelos], "nenhum")
sec("❌ Imports para arquivo que não existe", ["- `%s` — %s:%d" % x for x in quebrados], "nenhum ✅")
sec("📋 O plano/manual da Replit confere?", ["- %s %s `%s` (%s)" % ("✅" if ok else ("❓" if ok is None else "❌ não existe no código"), tipo, item, c) for c, tipo, item, ok in planos], "não achei plano/manual (.md) no projeto")
saida = os.path.join(DOWN, nome + "-raio-x"); os.makedirs(saida, exist_ok=True)
open(os.path.join(saida, "RAIO-X.md"), "w", encoding="utf-8").write("\n".join(md))
corpo = "".join("<h2>%s</h2>" % H.escape(l[3:]) if l.startswith("## ") else "<h1>%s</h1>" % H.escape(l[2:]) if l.startswith("# ") else "<div>%s</div>" % H.escape(l) for l in md if l)
open(os.path.join(saida, "RAIO-X.html"), "w", encoding="utf-8").write('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Raio-X %s</title><style>body{font:15px/1.5 system-ui;max-width:760px;margin:0 auto;padding:14px 16px;overflow-wrap:anywhere}h2{font-size:17px;margin-top:20px;border-bottom:1px solid #ccc}</style>%s' % (H.escape(nome), corpo))
print("\nResumo:")
print("  telas: %d | chamadas: %d | rotas no servidor: %d" % (len(set(telas)), len(chamadas), len(servidor)))
print("  ❌ chamadas sem rota: %d | 🌉 pontes: %d | ⚠️ modelos antigos: %d | ❌ imports quebrados: %d" % (len(quebradas), len(pontes), sum(1 for m in modelos if m[1]), len(quebrados)))
if planos: print("  plano confere: %d de %d itens" % (sum(1 for p in planos if p[3]), len(planos)))
print("Relatório em:", saida, "(RAIO-X.html para ler, RAIO-X.md para levar à IA)")
abrir_pasta(saida)
print("PRONTO")
