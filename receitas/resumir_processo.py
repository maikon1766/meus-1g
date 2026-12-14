# arquivo: resumir_processo.py
# ⚖️🤖 Resumir processo com IA — escolha o PDF: organiza (peças, datas, ordem, limpeza) E pede o resumo a uma IA grátis.
# No PC: dois cliques neste arquivo (precisa do Python). No AI Studio/Mini SK: ▶ Rodar no terminal.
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

import re, json, zipfile, datetime, html as H
pypdf = garantir("pypdf")
arqs = escolher("Escolha o processo (um ou vários PDFs, .txt, .docx)", [("Processo", "*.pdf *.txt *.docx"), ("Todos", "*.*")], varios=True)
if not arqs:
    cands = sorted([os.path.join(DOWN, a) for a in os.listdir(DOWN) if a.lower().endswith(".pdf")], key=os.path.getmtime)
    if not cands: print("Não achei PDF em", DOWN); print("PRONTO"); sys.exit()
    arqs = [cands[-1]]; print("Usei o PDF mais novo:", arqs[0])
# ---------- 1. ler páginas ----------
paginas = []  # {arq, n, texto}
for a in arqs:
    nome = os.path.basename(a)
    try:
        if a.lower().endswith(".pdf"):
            r = pypdf.PdfReader(a)
            for i, p in enumerate(r.pages, 1):
                paginas.append({"arq": nome, "n": i, "texto": p.extract_text() or ""})
            print("  lido:", nome, "-", len(r.pages), "pág.")
        elif a.lower().endswith(".docx"):
            x = zipfile.ZipFile(a).read("word/document.xml").decode("utf-8", "replace")
            x = re.sub(r"</w:p>", "\n", x); x = re.sub(r"<[^>]+>", "", x)
            paginas.append({"arq": nome, "n": 1, "texto": H.unescape(x)}); print("  lido:", nome)
        else:
            paginas.append({"arq": nome, "n": 1, "texto": open(a, encoding="utf-8", errors="replace").read()}); print("  lido:", nome)
    except Exception as e:
        print("  ! não consegui ler", nome, "-", str(e)[:80])
if not paginas: print("Nada para ler."); print("PRONTO"); sys.exit()
sem_texto = [p for p in paginas if len(p["texto"].strip()) < 20]
# ---------- 2. separar os documentos (PJe: "Num. 123 - Pág. 1"; eproc: "Evento 12, DESPADEC1, Página 1") ----------
RE_NUM = re.compile(r"Num\.\s*(\d{3,})\s*-\s*P[áa]g\.\s*(\d+)")
RE_EVT = re.compile(r"Evento\s+(\d+),\s*([A-Z0-9_]+),\s*P[áa]gina\s*(\d+)", re.I)
RE_ASS = re.compile(r"[Aa]ssinado eletronicamente por:?\s*([^\n\r]{3,80}?)\s*[-–,]\s*(?:em\s*)?(\d{2}/\d{2}/\d{4})")
RE_ASS2 = re.compile(r"[Dd]ocumento assinado eletronicamente por\s+([^,\n]{3,80}),[^\n]{0,120}?(\d{2}/\d{2}/\d{4})")
RE_NDOC = re.compile(r"N[úu]mero do documento:\s*(\d{12,})")
docs = []
for p in paginas:
    t = p["texto"]; m = RE_NUM.search(t); e = RE_EVT.search(t)
    chave = (p["arq"], "num", m.group(1)) if m else (p["arq"], "evt", e.group(1) + e.group(2)) if e else None
    if docs and chave and docs[-1]["chave"] == chave: docs[-1]["pags"].append(p)
    elif docs and not chave and docs[-1]["chave"] is None and docs[-1]["pags"][-1]["arq"] == p["arq"] and not re.match(r"\s*(EXCELENT|SENTEN|DECIS|DESPACHO|CERTID|ACÓRD|ATO ORDINAT)", t, re.I): docs[-1]["pags"].append(p)
    else: docs.append({"chave": chave, "pags": [p]})
# ---------- 3. limpar (só o que é rodapé/cabeçalho do sistema — nunca o texto do processo) ----------
LIXO = [re.compile(x, re.I) for x in [
    r"^\s*Num\.\s*\d{3,}\s*-\s*P[áa]g\.\s*\d+\s*$", r"^\s*Assinado eletronicamente por:.{0,120}$", r"^\s*N[úu]mero do documento:\s*\d+\s*$",
    r"^\s*https?://\S+\s*$", r"^\s*Este documento foi gerado pelo usu[áa]rio.{0,120}$", r"^\s*Documento assinado eletronicamente por .{0,300}$",
    r"^\s*Evento\s+\d+,\s*[A-Z0-9_]+,\s*P[áa]gina\s*\d+\s*$", r"^\s*A autenticidade (do|deste) documento pode ser conferida.{0,200}$",
    r"^\s*P[áa]gina\s+\d+\s+de\s+\d+\s*$", r"^\s*\d{1,4}\s*$", r"^\s*Identificador:? ?\w{0,40}$", r"^\s*[- _.]{3,}\s*$"]]
conta = {}
for p in paginas:
    for l in set(x.strip() for x in p["texto"].splitlines() if 5 < len(x.strip()) <= 120): conta[l] = conta.get(l, 0) + 1
repet = {l for l, n in conta.items() if len(paginas) >= 5 and n >= max(3, len(paginas) * 0.4)}
saiu = []
def limpar(t):
    fora = []
    linhas = []
    for l in t.splitlines():
        s = l.strip()
        if any(r.match(s) for r in LIXO) or s in repet: fora.append(s); continue
        linhas.append(l.rstrip())
    t = "\n".join(linhas)
    t = re.sub(r"(\w)-\n(\w)", r"\1\2", t)            # palavra quebrada no fim da linha
    t = re.sub(r"(?<![.:;!?)\]])\n(?=[a-zà-ú(])", " ", t)  # linha quebrada no meio da frase
    t = re.sub(r"[ \t]{2,}", " ", t); t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip(), fora
# ---------- 4. tipo, data, quem assinou, trecho decisivo ----------
TIPOS = [("Sentença", r"\bSENTEN[ÇC]A\b"), ("Acórdão", r"\bAC[ÓO]RD[ÃA]O\b|\bEMENTA\b"), ("Decisão", r"\bDECIS[ÃA]O\b"), ("Despacho", r"\bDESPACHO\b"),
         ("Ato ordinatório", r"ATO ORDINAT"), ("Certidão", r"\bCERTID[ÃA]O\b|\bCERTIFICO\b"), ("Laudo pericial", r"\bLAUDO\b|\bPER[IÍ]CIA\b|\bQUESITOS\b"),
         ("Embargos de declaração", r"EMBARGOS DE DECLARA"), ("Recurso", r"RECURSO INOMINADO|\bAPELA[ÇC][ÃA]O\b|AGRAVO|RECURSO ESPECIAL"),
         ("Contrarrazões", r"CONTRARRAZ"), ("Contestação", r"\bCONTESTA[ÇC][ÃA]O\b"), ("Réplica/Impugnação", r"\bR[ÉE]PLICA\b|IMPUGNA[ÇC][ÃA]O [ÀA] CONTESTA"),
         ("Petição inicial", r"EXCELENT[ÍI]SSIM[OA].{0,400}(prop(or|õe)|ajuiza|ingressar com|vem.{0,40}presen[çc]a)"), ("Petição", r"EXCELENT[ÍI]SSIM[OA]|\bvem\b.{0,60}\brequerer\b"),
         ("Mandado/Intimação", r"\bMANDADO\b|\bINTIMA[ÇC][ÃA]O\b|\bCITA[ÇC][ÃA]O\b"), ("Procuração", r"\bPROCURA[ÇC][ÃA]O\b|\bOUTORGANTE\b"),
         ("CNIS/INSS", r"\bCNIS\b|CADASTRO NACIONAL DE INFORMA|\bPPP\b|PERFIL PROFISSIOGR"), ("Documento pessoal/comprovante", r"\bCPF\b.{0,30}\bRG\b|COMPROVANTE")]
FIM = re.compile(r"(Ante o exposto|Diante do exposto|Pelo exposto|Isto posto|Isso posto|Posto isso|DISPOSITIVO|Por todo o exposto|Ante o acima|Em face do exposto|ACORDA[MN]?\b)", re.I)
def trecho(tipo, t):
    if tipo in ("Sentença", "Decisão", "Acórdão", "Despacho", "Ato ordinatório"):
        ms = list(FIM.finditer(t))
        if ms: return t[ms[-1].start():ms[-1].start() + 900]
        if tipo in ("Despacho", "Ato ordinatório"): return t[:600]
        m = re.search(r"\b(JULGO|DEFIRO|INDEFIRO|DETERMINO|HOMOLOGO|CONDENO|NEGO PROVIMENTO|DOU PROVIMENTO)\b", t)
        return t[m.start():m.start() + 700] if m else t[-700:]
    if tipo == "Laudo pericial":
        m = re.search(r"CONCLUS[ÃA]O|RESPOSTA[S]? AOS QUESITOS", t, re.I); return t[m.start():m.start() + 900] if m else ""
    if tipo in ("Petição inicial", "Petição", "Contestação", "Recurso", "Embargos de declaração", "Contrarrazões", "Réplica/Impugnação"):
        m = list(re.finditer(r"(DOS PEDIDOS|DO PEDIDO|DOS REQUERIMENTOS|Ante o exposto|Diante do exposto|requer\b)", t, re.I))
        return t[m[-1].start():m[-1].start() + 700] if m else ""
    return ""
def data_br(s):
    try: return datetime.datetime.strptime(s, "%d/%m/%Y")
    except Exception: return None
CNJ = None
lista = []
for i, d in enumerate(docs):
    bruto = "\n".join(p["texto"] for p in d["pags"])
    if not CNJ:
        m = re.search(r"\b\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}\b", bruto); CNJ = m.group(0) if m else None
    limpo, fora = limpar(bruto); saiu += fora
    cab = limpo[:1500].upper()
    achou = [(m.start(), k, n) for k, (n, r) in enumerate(TIPOS) for m in [re.search(r, cab, re.S | re.I)] if m]
    tipo = min(achou)[2] if achou else "Outro"
    a = RE_ASS.search(bruto) or RE_ASS2.search(bruto)
    quem, dt = (a.group(1).strip(), data_br(a.group(2))) if a else ("", None)
    if not dt:
        n = RE_NDOC.search(bruto)
        if n:
            try: dt = datetime.datetime.strptime(n.group(1)[:6], "%y%m%d")
            except Exception: pass
    if not dt:
        m = re.search(r"Data d[oa] (?:julgamento|sess[ãa]o|publica[çc][ãa]o)[^\d]{0,20}(\d{2}/\d{2}/\d{4})", limpo, re.I)
        if m: dt = data_br(m.group(1))
    if not dt:
        m = re.search(r"(\d{1,2}) de (janeiro|fevereiro|março|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro) de (\d{4})", limpo[-1500:], re.I)
        if m:
            meses = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
            dt = datetime.datetime(int(m.group(3)), meses.index(m.group(2).lower()) + 1, int(m.group(1)))
    pg = "%s p.%d" % (d["pags"][0]["arq"], d["pags"][0]["n"]) + ("–%d" % d["pags"][-1]["n"] if len(d["pags"]) > 1 else "")
    lista.append({"i": i, "tipo": tipo, "data": dt, "quem": quem, "pg": pg, "texto": limpo, "trecho": trecho(tipo, limpo).strip()})
ordem = sorted(lista, key=lambda x: (x["data"] or datetime.datetime(9999, 1, 1), x["i"]))
# ---------- 5. salvar ----------
base = os.path.splitext(os.path.basename(arqs[0]))[0]
saida = os.path.join(DOWN, base + "-organizado"); os.makedirs(saida, exist_ok=True)
fd = lambda d: d.strftime("%d/%m/%Y") if d else "sem data"
with open(os.path.join(saida, "TEXTO-LIMPO.txt"), "w", encoding="utf-8") as f:
    for x in ordem: f.write("\n\n==== %s — %s — %s ====\n%s" % (fd(x["data"]), x["tipo"], x["pg"], x["texto"]))
with open(os.path.join(saida, "O-QUE-SAIU.txt"), "w", encoding="utf-8") as f:
    f.write("Linhas tiradas (rodapés, assinaturas, links, cabeçalhos repetidos):\n\n" + "\n".join(sorted(set(saiu))))
md = ["# Processo " + (CNJ or base) + " — índice cronológico", "",
      "Gerado sem IA. Os trechos abaixo são COPIADOS do processo (não são resumo). Para a IA: resuma usando só este material e cite a página entre colchetes.", "",
      "| Data | Peça | Onde |", "|---|---|---|"] + ["| %s | %s | %s |" % (fd(x["data"]), x["tipo"], x["pg"]) for x in ordem] + [""]
for x in ordem:
    if x["trecho"]: md += ["## %s — %s [%s]" % (fd(x["data"]), x["tipo"], x["pg"]), x["trecho"], ""]
open(os.path.join(saida, "PARA-IA.md"), "w", encoding="utf-8").write("\n".join(md))
cards = []
for x in ordem:
    cards.append('<details class="d"><summary><b>%s</b> · %s <small>%s%s</small></summary>%s<pre>%s</pre></details>' % (
        fd(x["data"]), H.escape(x["tipo"]), H.escape(x["pg"]), (" · " + H.escape(x["quem"][:50])) if x["quem"] else "",
        ('<div class="tr"><b>Trecho decisivo (copiado do processo):</b><br>%s</div>' % H.escape(x["trecho"]).replace("\n", "<br>")) if x["trecho"] else "",
        H.escape(x["texto"])))
avis = ('<p class="av">⚠️ %d página(s) sem texto (escaneadas/foto) — precisam de OCR: %s</p>' % (len(sem_texto), ", ".join("%s p.%d" % (p["arq"], p["n"]) for p in sem_texto[:30]))) if sem_texto else ""
pag = ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%s</title>'
       '<style>html,body{overscroll-behavior:none}body{font:15px/1.5 system-ui;max-width:820px;margin:0 auto;padding:12px 16px 40px;background:#f6f7f9;color:#1d2330}'
       '@media(prefers-color-scheme:dark){body{background:#0f141b;color:#e6edf3}.d{background:#18202b!important}.tr{background:#1f2a1f!important}}'
       '.d{background:#fff;border:1px solid #ccd;border-radius:10px;margin:8px 0;padding:8px 10px}summary{cursor:pointer}small{opacity:.7}'
       'pre{white-space:pre-wrap;overflow-wrap:anywhere;font:13px/1.5 system-ui;max-height:60vh;overflow:auto}.tr{background:#eef8ee;border-radius:8px;padding:8px;margin:8px 0;white-space:normal}'
       '.av{color:#a16207}input{width:100%%;padding:9px;border-radius:8px;border:1px solid #ccd;font-size:15px}</style>'
       '<h1 style="font-size:19px">📂 %s</h1><p>%d peça(s) em ordem cronológica · %d página(s)</p>%s'
       '<input id="q" placeholder="🔍 Procurar no processo (ex.: laudo, DIB, honorários)">%s'
       '<script>q.oninput=function(){var v=q.value.toLowerCase();document.querySelectorAll(".d").forEach(function(d){var t=d.textContent.toLowerCase();d.style.display=!v||t.indexOf(v)>=0?"":"none";if(v&&t.indexOf(v)>=0)d.open=true})}</script>') % (
       H.escape(CNJ or base), H.escape("Processo " + (CNJ or base)), len(ordem), len(paginas), avis, "".join(cards))
open(os.path.join(saida, "PROCESSO-ORGANIZADO.html"), "w", encoding="utf-8").write(pag)
print("\nPeças achadas (em ordem):")
for x in ordem: print("  %s  %-24s %s" % (fd(x["data"]), x["tipo"], x["pg"]))
if sem_texto: print("Atenção: %d página(s) sem texto (foto/escaneada)." % len(sem_texto))
print("\nTirei %d linha(s) de rodapé/assinatura (lista em O-QUE-SAIU.txt). O texto do processo não foi cortado." % len(saiu))
print("Pasta:", saida)
print("  PROCESSO-ORGANIZADO.html  -> abrir e ler (com busca)")
print("  PARA-IA.md                -> levar para a IA resumir gastando pouco")
print("  TEXTO-LIMPO.txt           -> o processo inteiro limpo, em ordem")

# ---------- 6. resumo com IA (grátis) ----------
import urllib.request, urllib.error
ARQ_CHAVE = os.path.join(os.path.expanduser("~"), ".sk_chave_ia")
def pedir_chave():
    k = os.environ.get("SK_CHAVE_IA", "").strip()
    if not k and os.path.exists(ARQ_CHAVE):
        k = open(ARQ_CHAVE, encoding="utf-8").read().strip()
    if k: return k
    print("\nPara o RESUMO, preciso de uma chave de IA GRÁTIS (fica só neste computador, em", ARQ_CHAVE + ").")
    print("  Gemini: aistudio.google.com  ·  Groq: console.groq.com  ·  OpenRouter: openrouter.ai  ·  ou escreva ollama")
    try:
        import tkinter as tk
        from tkinter import simpledialog
        r = tk.Tk(); r.withdraw(); r.attributes("-topmost", True)
        k = simpledialog.askstring("Chave da IA", "Cole a chave (Gemini, Groq, OpenRouter) ou escreva ollama.\nFica só neste computador.", show="*") or ""
        r.destroy()
    except Exception:
        try: k = input("Cole a chave aqui e aperte Enter (ou só Enter para pular): ").strip()
        except Exception: k = ""
    if k:
        with open(ARQ_CHAVE, "w", encoding="utf-8") as f: f.write(k)
        try: os.chmod(ARQ_CHAVE, 0o600)
        except Exception: pass
    return k
def http(url, dados=None, cab=None):
    req = urllib.request.Request(url, data=json.dumps(dados).encode() if dados is not None else None, headers=dict({"Content-Type": "application/json"}, **(cab or {})))
    with urllib.request.urlopen(req, timeout=180) as r: return json.loads(r.read().decode("utf-8"))
def escolher_modelo(lista, prefs):
    for p in prefs:
        for m in lista:
            if p in m: return m
    return lista[0] if lista else None
def perguntar_ia(chave, sistema, texto):
    base = os.environ.get("SK_IA_BASE")
    if chave.startswith("AIza") and not base:
        ms = http("https://generativelanguage.googleapis.com/v1beta/models?key=" + chave).get("models", [])
        nomes = [m["name"].replace("models/", "") for m in ms if "generateContent" in m.get("supportedGenerationMethods", [])]
        mod = os.environ.get("SK_MODELO") or escolher_modelo([n for n in nomes if "flash" in n and "lite" not in n] or nomes, ["flash"])
        print("🤖 Gemini, modelo", mod)
        j = http("https://generativelanguage.googleapis.com/v1beta/models/" + mod + ":generateContent?key=" + chave,
                 {"systemInstruction": {"parts": [{"text": sistema}]}, "contents": [{"role": "user", "parts": [{"text": texto}]}]})
        return "".join(p.get("text", "") for p in j["candidates"][0]["content"]["parts"])
    if not base:
        base = "https://api.groq.com/openai/v1" if chave.startswith("gsk_") else "https://openrouter.ai/api/v1" if chave.startswith("sk-or-") else "http://localhost:11434/v1" if chave.lower() == "ollama" else "https://api.openai.com/v1"
    cab = {} if chave.lower() == "ollama" else {"Authorization": "Bearer " + chave}
    mod = os.environ.get("SK_MODELO")
    if not mod:
        try: nomes = [m["id"] for m in http(base + "/models", cab=cab).get("data", [])]
        except Exception: nomes = []
        mod = escolher_modelo(nomes, [":free", "70b", "versatile", "llama", "qwen", "gpt"]) if "openrouter" in base else escolher_modelo(nomes, ["70b", "versatile", "llama", "qwen", "gpt"])
    print("🤖", base.split("/")[2], "modelo", mod)
    j = http(base + "/chat/completions", {"model": mod, "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": texto}]}, cab)
    return j["choices"][0]["message"]["content"]
SISTEMA = ("Você é assistente de um advogado brasileiro. Responda em português simples. Use SÓ o material do processo enviado — "
           "não invente fatos, datas, números de processo nem jurisprudência. Cite a página entre colchetes, ex.: [p.12]. "
           "Se algo não estiver no material, diga 'não consta no material'.")
PEDIDO = ("Faça um RESUMO deste processo com estas partes:\n"
          "1) EM QUE PÉ ESTÁ (situação atual, em 2 ou 3 frases)\n2) LINHA DO TEMPO (data — o que aconteceu [página])\n"
          "3) ÚLTIMA DECISÃO e o que ela manda fazer\n4) PRAZOS E PRÓXIMO PASSO POSSÍVEL (deixe claro que o advogado deve conferir o prazo no sistema)\n"
          "5) PONTOS DE ATENÇÃO (o que pode dar problema)\n\nMATERIAL:\n\n")
material = open(os.path.join(saida, "PARA-IA.md"), encoding="utf-8").read()
limpo = open(os.path.join(saida, "TEXTO-LIMPO.txt"), encoding="utf-8").read()
if len(material) + len(limpo) < 90000: material += "\n\n# TEXTO COMPLETO (limpo, em ordem)\n" + limpo
else: material += "\n\n# FIM DO TEXTO (últimas peças)\n" + limpo[-40000:]
chave = pedir_chave()
if not chave:
    print("\nSem chave: fiz só a organização. O PARA-IA.md está pronto para colar em qualquer IA.")
else:
    try:
        print("\n⏳ Pedindo o resumo para a IA (pode levar 1 minuto)…")
        resumo = perguntar_ia(chave, SISTEMA, PEDIDO + material)
        open(os.path.join(saida, "RESUMO-IA.md"), "w", encoding="utf-8").write("# Resumo do processo " + (CNJ or base) + "\n\n(Feito por IA a partir do PDF — confira as páginas citadas e os prazos no sistema.)\n\n" + resumo)
        open(os.path.join(saida, "RESUMO-IA.html"), "w", encoding="utf-8").write('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Resumo</title><style>body{font:16px/1.6 system-ui;max-width:780px;margin:0 auto;padding:14px 16px;white-space:pre-wrap}</style>' + H.escape("Resumo do processo " + (CNJ or base) + "\n(Feito por IA a partir do PDF — confira as páginas e os prazos no sistema.)\n\n" + resumo))
        print("\n" + "=" * 60 + "\n" + resumo + "\n" + "=" * 60)
        print("\n✅ Resumo salvo em RESUMO-IA.md e RESUMO-IA.html")
    except urllib.error.HTTPError as e:
        corpo = e.read().decode("utf-8", "replace")[:300]
        print("\n❌ A IA recusou (" + str(e.code) + "):", corpo)
        if e.code in (400, 401, 403): print("   A chave pode estar errada. Para trocar, apague o arquivo", ARQ_CHAVE, "e rode de novo.")
    except Exception as e:
        print("\n❌ Não consegui falar com a IA:", e, "\n   A organização ficou pronta; o PARA-IA.md pode ser colado em qualquer IA.")
abrir_pasta(saida)
print("PRONTO")
