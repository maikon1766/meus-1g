# arquivo: desfazer_organizar.py
# ↩️ Desfazer organização — Volta os arquivos para onde estavam antes do "Organizar".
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

import json
pasta = escolher("Qual pasta voltar como era? (Cancelar = Downloads)", pasta=True) or DOWN
arq = os.path.join(pasta, "_organizador_log.json")
if not os.path.exists(arq):
    print("Não achei o registro da organização nesta pasta:", pasta); print("PRONTO"); sys.exit()
log = json.load(open(arq, encoding="utf-8")); n = 0
for orig, dest in reversed(log):
    if os.path.exists(dest) and not os.path.exists(orig):
        shutil.move(dest, orig); n += 1
for g in set(os.path.dirname(d) for _, d in log):
    try: os.rmdir(g)
    except OSError: pass
os.rename(arq, arq + ".usado")
print("%d arquivo(s) voltaram para o lugar." % n)
print("PRONTO")
