# arquivo: juntar_pdfs.py
# 📎 Juntar PDFs — Escolha vários PDFs e eles viram um só (na ordem do nome).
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

import datetime
pypdf = garantir("pypdf")
arqs = escolher("Escolha os PDFs para juntar (na ordem do nome)", [("PDF", "*.pdf")], varios=True)
if not arqs:
    pj = os.path.join(DOWN, "Juntar")
    os.makedirs(pj, exist_ok=True)
    arqs = [os.path.join(pj, a) for a in os.listdir(pj) if a.lower().endswith(".pdf")]
    if not arqs:
        print("Ponha os PDFs na pasta", pj, "e rode de novo."); print("PRONTO"); sys.exit()
arqs = sorted(arqs, key=lambda c: os.path.basename(c).lower())
w = pypdf.PdfWriter(); pags = 0
for c in arqs:
    try:
        r = pypdf.PdfReader(c)
        for p in r.pages: w.add_page(p); pags += 1
        print("  +", os.path.basename(c), "(%d pág.)" % len(r.pages))
    except Exception as e:
        print("  ! pulei", os.path.basename(c), "-", str(e)[:80])
saida = os.path.join(os.path.dirname(arqs[0]), "juntado_" + datetime.datetime.now().strftime("%Y%m%d_%H%M") + ".pdf")
with open(saida, "wb") as f: w.write(f)
print("\nJuntei %d arquivo(s), %d página(s): %s" % (len(arqs), pags, saida))
abrir_pasta(os.path.dirname(saida))
print("PRONTO")
