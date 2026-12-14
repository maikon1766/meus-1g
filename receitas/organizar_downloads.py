# arquivo: organizar_downloads.py
# 🗂 Organizar a pasta Downloads — Separa os arquivos em pastas (PDFs, Imagens, Documentos…). Não apaga nada e dá para desfazer.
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
GRUPOS = {
    "PDFs": ".pdf", "Imagens": ".jpg .jpeg .png .gif .webp .heic .bmp .svg",
    "Documentos": ".doc .docx .odt .rtf .txt .md", "Planilhas": ".xls .xlsx .ods .csv",
    "Compactados": ".zip .rar .7z .tar .gz", "Programas": ".exe .msi .apk .bat",
    "Audio e Video": ".mp3 .ogg .opus .m4a .wav .mp4 .mkv .webm .mov",
    "Paginas e Codigo": ".html .htm .js .css .json .py .ts .tsx",
}
PULA = (".crdownload", ".part", ".tmp", ".download")
pasta = escolher("Qual pasta organizar? (Cancelar = Downloads)", pasta=True) or DOWN
print("Organizando:", pasta)
log, n = [], 0
for nome in sorted(os.listdir(pasta)):
    cam = os.path.join(pasta, nome)
    if not os.path.isfile(cam) or nome.startswith("_organizador") or nome.lower().endswith(PULA): continue
    ext = os.path.splitext(nome)[1].lower()
    grupo = next((g for g, e in GRUPOS.items() if ext and ext in e.split()), "Outros")
    dest_dir = os.path.join(pasta, grupo); os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, nome); i = 2
    while os.path.exists(dest):
        b, e = os.path.splitext(nome); dest = os.path.join(dest_dir, "%s (%d)%s" % (b, i, e)); i += 1
    shutil.move(cam, dest); log.append([cam, dest]); n += 1
    print("  ->", grupo + "/", os.path.basename(dest))
with open(os.path.join(pasta, "_organizador_log.json"), "w", encoding="utf-8") as f:
    json.dump(log, f, ensure_ascii=False, indent=1)
print("\n%d arquivo(s) guardados em pastas. Nada foi apagado." % n)
print("Para voltar como estava: receita 'Desfazer organização'.")
abrir_pasta(pasta)
print("PRONTO")
