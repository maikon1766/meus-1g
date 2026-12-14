#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SK Jurídico — Consertador Automático v1.0
Lê o ZIP do projeto, aplica correções seguras e gera um ZIP limpo.
NUNCA altera o ZIP original — sempre cria um novo arquivo.

Correções aplicadas:
  1. Remove referências Replit (AI_INTEGRATIONS_*, REPLIT_*)
  2. Corrige imports quebrados (caminhos errados)
  3. Adiciona shims para módulos que faltam
  4. Corrige BrowserRouter → HashRouter (para rodar sem servidor)
  5. Corrige variáveis de ambiente (import.meta.env, process.env)
  6. Remove dependências problemáticas do package.json
  7. Gera relatório completo do que foi feito
"""

import os, re, json, zipfile, sys, shutil
from pathlib import Path
from datetime import datetime
from copy import deepcopy

# ─── configuração ─────────────────────────────────────────────────────────────

PASTA_SAIDA = Path.home() / "Downloads" / "sk-consertado"
IGNORAR     = {"node_modules", ".git", "dist", "build", ".cache", "__pycache__"}
EXTS_COD    = {".tsx", ".ts", ".jsx", ".js", ".mjs"}

# ─── substituições diretas no código ─────────────────────────────────────────
# Cada item: (descrição, padrão regex, substituição)

SUBS_CODIGO = [

    # ── Replit ────────────────────────────────────────────────────────────────
    (
        "Remove chave Replit Gemini",
        re.compile(r'process\.env\.AI_INTEGRATIONS_GEMINI_API_KEY\s*\|\|?\s*', re.S),
        ""
    ),
    (
        "Remove chave Replit OpenAI",
        re.compile(r'process\.env\.AI_INTEGRATIONS_OPENAI_API_KEY\s*\|\|?\s*', re.S),
        ""
    ),
    (
        "Remove qualquer AI_INTEGRATIONS_*",
        re.compile(r'process\.env\.AI_INTEGRATIONS_[A-Z_]+\s*(?:\|\|?\s*)?', re.S),
        ""
    ),
    (
        "Remove REPLIT_*",
        re.compile(r'process\.env\.REPLIT_[A-Z_]+\s*(?:\|\|?\s*)?', re.S),
        ""
    ),
    (
        "Remove import.meta.env.VITE_REPLIT_*",
        re.compile(r'import\.meta\.env\.VITE_REPLIT_[A-Z_]+\s*(?:\|\|?\s*)?', re.S),
        ""
    ),

    # ── variáveis de ambiente ─────────────────────────────────────────────────
    (
        "Corrige import.meta.env para window.__ENV__",
        re.compile(r'\bimport\.meta\.env\b'),
        "(window.__ENV__||{})"
    ),
    (
        "Corrige process.env para window.__ENV__",
        re.compile(r'\bprocess\.env\b'),
        "(window.__ENV__||{})"
    ),

    # ── roteamento ────────────────────────────────────────────────────────────
    (
        "Corrige BrowserRouter → HashRouter",
        re.compile(r'\bBrowserRouter\b'),
        "HashRouter"
    ),
    (
        "Corrige createBrowserRouter → createHashRouter",
        re.compile(r'\bcreateBrowserRouter\b'),
        "createHashRouter"
    ),
    (
        "Adiciona HashRouter nos imports react-router-dom",
        re.compile(r"(from\s+['\"]react-router-dom['\"].*?)(BrowserRouter)"),
        r"\1HashRouter"
    ),

    # ── fetch com URL relativa sem / ──────────────────────────────────────────
    (
        "Corrige fetch('api/...) → fetch('/api/...)",
        re.compile(r'''fetch\(\s*(['"`])api/'''),
        r"fetch(\1/api/"
    ),

    # ── console.log em produção ───────────────────────────────────────────────
    # (apenas comentamos, não removemos — para não quebrar lógica)
    # (
    #     "Comenta console.log",
    #     re.compile(r'^(\s*)console\.log\(', re.MULTILINE),
    #     r"\1// console.log("
    # ),
]

# ─── shims para módulos que costumam faltar ───────────────────────────────────
# Se o import existir no código mas o arquivo não existir no projeto,
# criamos um arquivo substituto mínimo.

SHIMS = {
    "lib/queryClient": """
import { QueryClient } from "@tanstack/react-query";
export const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, staleTime: 30000 } }
});
export default queryClient;
""",
    "lib/utils": """
export function cn(...classes) {
  return classes.filter(Boolean).join(" ");
}
export function formatDate(d) {
  if (!d) return "";
  return new Date(d).toLocaleDateString("pt-BR");
}
export function formatCurrency(v) {
  return new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(v || 0);
}
""",
    "lib/api": """
export async function apiGet(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error("Erro " + r.status + ": " + url);
  return r.json();
}
export async function apiPost(url, body) {
  const r = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body)
  });
  if (!r.ok) throw new Error("Erro " + r.status + ": " + url);
  return r.json();
}
export async function apiPut(url, body) {
  const r = await fetch(url, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body)
  });
  if (!r.ok) throw new Error("Erro " + r.status + ": " + url);
  return r.json();
}
export async function apiDelete(url) {
  const r = await fetch(url, { method: "DELETE" });
  if (!r.ok) throw new Error("Erro " + r.status + ": " + url);
  return r.json();
}
""",
    "lib/hooks/use-toast": """
import { useState } from "react";
export function useToast() {
  const [toasts, setToasts] = useState([]);
  function toast({ title, description, variant }) {
    const id = Date.now();
    setToasts(t => [...t, { id, title, description, variant }]);
    setTimeout(() => setToasts(t => t.filter(x => x.id !== id)), 4000);
  }
  return { toast, toasts };
}
export { useToast as default };
""",
    "lib/hooks/use-mobile": """
import { useState, useEffect } from "react";
export function useIsMobile() {
  const [mobile, setMobile] = useState(window.innerWidth < 768);
  useEffect(() => {
    const fn = () => setMobile(window.innerWidth < 768);
    window.addEventListener("resize", fn);
    return () => window.removeEventListener("resize", fn);
  }, []);
  return mobile;
}
export default useIsMobile;
""",
    "lib/sync-storage": """
export async function initSyncStorage() { return true; }
export async function getItem(store, key) {
  try { return JSON.parse(localStorage.getItem(store + ":" + key)); } catch { return null; }
}
export async function setItem(store, key, value) {
  localStorage.setItem(store + ":" + key, JSON.stringify(value));
}
export async function removeItem(store, key) {
  localStorage.removeItem(store + ":" + key);
}
export async function getAllItems(store) {
  const r = [];
  for (let i = 0; i < localStorage.length; i++) {
    const k = localStorage.key(i);
    if (k && k.startsWith(store + ":")) {
      try { r.push(JSON.parse(localStorage.getItem(k))); } catch {}
    }
  }
  return r;
}
""",
    "lib/legal-formatter": """
export function formatarABNT(html) { return html; }
export function formatarSecao(texto) {
  return texto.replace(/^(DOS? |DA |DO |DAS |DES )/i, s => s.toUpperCase());
}
export default { formatarABNT, formatarSecao };
""",
}

# ─── dependências a remover do package.json ──────────────────────────────────
# (causam problemas fora do Replit ou não são necessárias no HTML final)

DEPS_REMOVER = {
    "@replit/vite-plugin-runtime-error-modal",
    "@replit/vite-plugin-cartographer",
    "vite-plugin-singlefile",   # só funciona no build, não no HTML
}

# ─── utilitários ─────────────────────────────────────────────────────────────

def ler_zip(caminho_zip: str) -> dict:
    arquivos = {}
    with zipfile.ZipFile(caminho_zip, "r") as z:
        nomes = z.namelist()
        raiz  = ""
        if nomes:
            p0 = nomes[0].split("/")
            if len(p0) > 1:
                c = p0[0] + "/"
                if all(n.startswith(c) or n == p0[0] for n in nomes):
                    raiz = c
        for nome in nomes:
            partes = nome.replace(raiz, "", 1).split("/")
            if any(p in IGNORAR for p in partes):
                continue
            if nome.endswith("/"):
                continue
            caminho_rel = nome[len(raiz):]
            try:
                arquivos[caminho_rel] = z.read(nome)
            except Exception:
                pass
    return arquivos

def eh_texto(dados: bytes) -> bool:
    try:
        dados[:512].decode("utf-8")
        return True
    except Exception:
        return False

def decodificar(dados: bytes) -> str:
    for enc in ("utf-8", "latin-1", "cp1252"):
        try:
            return dados.decode(enc)
        except Exception:
            pass
    return dados.decode("utf-8", errors="replace")

# ─── correções ────────────────────────────────────────────────────────────────

def corrigir_codigo(caminho: str, texto: str) -> tuple[str, list]:
    """Aplica todas as substituições no texto. Retorna (novo_texto, lista_de_mudanças)."""
    mudancas = []
    novo = texto
    for desc, pat, rep in SUBS_CODIGO:
        resultado = pat.sub(rep, novo)
        if resultado != novo:
            qtd = len(pat.findall(novo))
            mudancas.append(f"{desc} ({qtd}x)")
            novo = resultado
    return novo, mudancas

def corrigir_package_json(texto: str) -> tuple[str, list]:
    """Remove dependências problemáticas do package.json."""
    mudancas = []
    try:
        dados = json.loads(texto)
        for secao in ("dependencies", "devDependencies"):
            if secao not in dados:
                continue
            for dep in list(dados[secao].keys()):
                if dep in DEPS_REMOVER:
                    del dados[secao][dep]
                    mudancas.append(f"Removida dependência: {dep}")
        # corrigir scripts que referenciam Replit
        if "scripts" in dados:
            for k, v in list(dados["scripts"].items()):
                if "replit" in v.lower():
                    dados["scripts"][k] = v.replace("--replit", "").strip()
                    mudancas.append(f"Script corrigido: {k}")
        return json.dumps(dados, ensure_ascii=False, indent=2), mudancas
    except Exception as e:
        return texto, [f"⚠️ Não foi possível parsear package.json: {e}"]

def detectar_imports_quebrados(caminho: str, texto: str, todos_arquivos: set) -> list:
    """Detecta imports relativos que apontam para arquivos inexistentes."""
    quebrados = []
    re_imp = re.compile(r'''(?:import|from)\s+['"](\.[^'"]+)['"]''')
    base = Path(caminho).parent
    exts = ["", ".tsx", ".ts", ".jsx", ".js", ".mjs"]
    for m in re_imp.finditer(texto):
        esp = m.group(1)
        alvo = str(base / esp).replace("\\", "/").lstrip("./")
        # normalizar
        partes = []
        for p in alvo.split("/"):
            if p == "..":
                if partes: partes.pop()
            elif p and p != ".":
                partes.append(p)
        alvo_norm = "/".join(partes)
        existe = any(
            alvo_norm + e in todos_arquivos or
            alvo_norm + "/index" + e in todos_arquivos
            for e in exts
        )
        if not existe:
            quebrados.append((caminho, esp, alvo_norm))
    return quebrados

def adicionar_shims(arquivos: dict, todos_caminhos: set) -> tuple[dict, list]:
    """Adiciona shims para módulos que faltam mas são importados."""
    adicionados = []
    re_imp = re.compile(r'''(?:import|from)\s+['"](@?[^'"./][^'"]*|[~@][^'"]+)['"]''')

    # coletar todos os imports externos que parecem internos (@/, ~/, lib/, etc.)
    imports_internos = set()
    for caminho, dados in list(arquivos.items()):
        if Path(caminho).suffix.lower() not in EXTS_COD:
            continue
        texto = decodificar(dados) if isinstance(dados, bytes) else dados
        for m in re_imp.finditer(texto):
            imp = m.group(1)
            if imp.startswith(("@/", "~/", "lib/", "hooks/", "components/", "pages/", "utils/")):
                # normalizar
                limpo = imp.lstrip("@/").lstrip("~/")
                imports_internos.add(limpo)

    # para cada import interno, verificar se existe e criar shim se não existir
    for imp in imports_internos:
        # verificar em vários prefixos
        prefixos = ["", "client/src/", "src/", "app/"]
        exts = ["", ".tsx", ".ts", ".jsx", ".js"]
        existe = any(
            pref + imp + e in todos_caminhos or
            pref + imp + "/index" + e in todos_caminhos
            for pref in prefixos for e in exts
        )
        if not existe and imp in SHIMS:
            caminho_shim = "client/src/" + imp + ".ts"
            arquivos[caminho_shim] = SHIMS[imp].encode("utf-8")
            adicionados.append(caminho_shim)

    return arquivos, adicionados

# ─── gerar relatório HTML ─────────────────────────────────────────────────────

def gerar_relatorio(relatorio: dict, nome_zip: str) -> str:
    def esc(s): return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

    linhas_mud = ""
    for arq, mds in relatorio["mudancas"].items():
        for m in mds:
            cor = "am" if "⚠️" in m else "vd"
            linhas_mud += f'<tr><td><code>{esc(arq)}</code></td><td><span class="tag tag-{cor}">{esc(m)}</span></td></tr>'

    linhas_shim = "".join(
        f'<tr><td><code>{esc(s)}</code></td><td><span class="tag tag-az">✅ criado</span></td></tr>'
        for s in relatorio["shims"]
    )
    linhas_qbr = "".join(
        f'<tr><td><code>{esc(a)}</code></td><td><code>{esc(e)}</code></td></tr>'
        for a, e, _ in relatorio["quebrados"][:30]
    )

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Relatório — SK Consertador</title>
<style>
body{{font:15px/1.6 system-ui;max-width:960px;margin:0 auto;padding:14px 16px 48px;color:#1f2330;background:#fffdf8}}
h1{{font-size:22px}}h2{{border-bottom:2px solid #e3ddc8;padding-bottom:4px;margin-top:24px}}
.mu{{color:#6b7280;font-size:13px}}
table{{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0}}
td,th{{border:1px solid #e3ddc8;padding:7px 9px;vertical-align:top}}
th{{background:#2563eb;color:#fff}}
code{{background:#f1ede0;padding:1px 5px;border-radius:4px;font:13px ui-monospace,monospace;overflow-wrap:anywhere}}
.tag{{display:inline-block;font-size:11px;padding:2px 7px;border-radius:20px;font-weight:600}}
.tag-vd{{background:#dcfce7;color:#15803d}}.tag-vm{{background:#fee2e2;color:#b91c1c}}
.tag-am{{background:#fef9c3;color:#a16207}}.tag-az{{background:#dbeafe;color:#1d4ed8}}
.resumo{{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:8px;margin:10px 0}}
.card{{background:#fff;border:1px solid #e3ddc8;border-radius:10px;padding:12px;text-align:center}}
.card b{{display:block;font-size:28px;color:#2563eb}}.card span{{font-size:12px;color:#6b7280}}
.alerta{{padding:10px 14px;border-radius:8px;margin:8px 0;font-size:14px}}
.alerta.vd{{background:#dcfce7;border-left:4px solid #15803d}}
.alerta.am{{background:#fef9c3;border-left:4px solid #a16207}}
</style>
</head>
<body>
<h1>🔧 Relatório — SK Consertador</h1>
<p class="mu">Original: <b>{esc(nome_zip)}</b> · {datetime.now().strftime("%d/%m/%Y %H:%M")}</p>

<div class="alerta vd">
  ✅ ZIP original <b>não foi alterado</b>. Um novo ZIP limpo foi gerado em Downloads/sk-consertado/
</div>

<h2>📊 Resumo</h2>
<div class="resumo">
  <div class="card"><b>{relatorio["total_arquivos"]}</b><span>arquivos no ZIP</span></div>
  <div class="card"><b>{relatorio["arquivos_alterados"]}</b><span>arquivos corrigidos</span></div>
  <div class="card"><b>{relatorio["total_mudancas"]}</b><span>correções aplicadas</span></div>
  <div class="card"><b>{len(relatorio["shims"])}</b><span>shims criados</span></div>
  <div class="card"><b>{len(relatorio["quebrados"])}</b><span>imports suspeitos</span></div>
</div>

<h2>✅ Correções aplicadas ({relatorio["total_mudancas"]})</h2>
{"<p class='mu'>Nenhuma correção necessária.</p>" if not relatorio["mudancas"] else
f'<table><tr><th>Arquivo</th><th>Correção</th></tr>{linhas_mud}</table>'}

<h2>🧩 Shims criados ({len(relatorio["shims"])})</h2>
{"<p class='mu'>Nenhum shim necessário.</p>" if not relatorio["shims"] else
f'<table><tr><th>Arquivo criado</th><th>Status</th></tr>{linhas_shim}</table>'}

<h2>⚠️ Imports ainda suspeitos ({len(relatorio["quebrados"])})</h2>
<p class="mu">Estes imports não foram encontrados e não têm shim automático. O conversor vai substituí-los por módulo vazio.</p>
{"<p class='mu'>Nenhum import suspeito.</p>" if not relatorio["quebrados"] else
f'<table><tr><th>Arquivo</th><th>Import</th></tr>{linhas_qbr}</table>'}

</body></html>"""

# ─── principal ────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("SK Jurídico — Consertador Automático v1.0")
    print("NUNCA altera o ZIP original.")
    print("=" * 60)

    # encontrar ZIP
    zip_path = None
    if len(sys.argv) > 1 and sys.argv[1].endswith(".zip"):
        zip_path = sys.argv[1]
    if not zip_path:
        downloads = Path.home() / "Downloads"
        candidatos = sorted(
            [p for p in downloads.glob("sk-juridico*.zip")
             if "consertado" not in p.name],
            key=lambda p: p.stat().st_mtime, reverse=True
        )
        if candidatos:
            zip_path = str(candidatos[0])
            print(f"ZIP encontrado: {zip_path}")
    if not zip_path:
        zip_path = input("\nCaminho do ZIP original: ").strip().strip('"').strip("'")
    if not zip_path or not Path(zip_path).exists():
        print("❌ Arquivo não encontrado.")
        sys.exit(1)

    nome_zip  = Path(zip_path).name
    nome_saida = nome_zip.replace(".zip", "-consertado.zip")
    print(f"\n📂 Lendo: {nome_zip}")

    # ler ZIP
    arquivos_bytes = ler_zip(zip_path)
    print(f"   {len(arquivos_bytes)} arquivo(s) carregado(s)")

    todos_caminhos = set(arquivos_bytes.keys())
    relatorio = {
        "total_arquivos":    len(arquivos_bytes),
        "arquivos_alterados":0,
        "total_mudancas":    0,
        "mudancas":          {},
        "shims":             [],
        "quebrados":         [],
    }

    # ── passo 1: corrigir código ──────────────────────────────────────────────
    print("\n🔧 Passo 1: corrigindo código...")
    arquivos_novos = {}
    for caminho, dados in arquivos_bytes.items():
        ext = Path(caminho).suffix.lower()

        # arquivos binários — copiar sem alterar
        if not eh_texto(dados[:512]):
            arquivos_novos[caminho] = dados
            continue

        texto = decodificar(dados)

        if ext in EXTS_COD:
            novo, mudancas = corrigir_codigo(caminho, texto)
            if mudancas:
                relatorio["mudancas"][caminho] = mudancas
                relatorio["arquivos_alterados"] += 1
                relatorio["total_mudancas"] += len(mudancas)
                print(f"   ✅ {caminho}: {len(mudancas)} correção(ões)")
            arquivos_novos[caminho] = novo.encode("utf-8")

        elif caminho.endswith("package.json") and "node_modules" not in caminho:
            novo, mudancas = corrigir_package_json(texto)
            if mudancas:
                relatorio["mudancas"][caminho] = mudancas
                relatorio["arquivos_alterados"] += 1
                relatorio["total_mudancas"] += len(mudancas)
                print(f"   ✅ {caminho}: {len(mudancas)} correção(ões)")
            arquivos_novos[caminho] = novo.encode("utf-8")

        else:
            arquivos_novos[caminho] = dados

    # ── passo 2: detectar imports quebrados ───────────────────────────────────
    print("\n🔍 Passo 2: detectando imports quebrados...")
    for caminho, dados in arquivos_novos.items():
        if Path(caminho).suffix.lower() not in EXTS_COD:
            continue
        texto = decodificar(dados) if isinstance(dados, bytes) else dados
        qbr = detectar_imports_quebrados(caminho, texto, todos_caminhos)
        relatorio["quebrados"].extend(qbr)
    print(f"   {len(relatorio['quebrados'])} import(s) suspeito(s)")

    # ── passo 3: adicionar shims ──────────────────────────────────────────────
    print("\n🧩 Passo 3: adicionando shims para módulos faltando...")
    arquivos_novos, shims = adicionar_shims(arquivos_novos, todos_caminhos)
    relatorio["shims"] = shims
    for s in shims:
        print(f"   ✅ Shim criado: {s}")
    if not shims:
        print("   Nenhum shim necessário.")

    # ── passo 4: salvar ZIP limpo ─────────────────────────────────────────────
    print("\n📦 Passo 4: gerando ZIP limpo...")
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    saida_zip  = PASTA_SAIDA / nome_saida
    saida_rel  = PASTA_SAIDA / "RELATORIO.html"
    saida_txt  = PASTA_SAIDA / "RELATORIO.txt"

    with zipfile.ZipFile(str(saida_zip), "w", zipfile.ZIP_DEFLATED) as z:
        for caminho, dados in arquivos_novos.items():
            if isinstance(dados, str):
                dados = dados.encode("utf-8")
            z.writestr(caminho, dados)

    # relatório HTML
    saida_rel.write_text(
        gerar_relatorio(relatorio, nome_zip),
        encoding="utf-8"
    )

    # relatório TXT
    linhas_txt = [
        "=" * 60,
        "SK JURÍDICO — RELATÓRIO DO CONSERTADOR",
        f"Original:  {nome_zip}",
        f"Gerado:    {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        "=" * 60,
        f"Arquivos no ZIP:      {relatorio['total_arquivos']}",
        f"Arquivos corrigidos:  {relatorio['arquivos_alterados']}",
        f"Correções aplicadas:  {relatorio['total_mudancas']}",
        f"Shims criados:        {len(relatorio['shims'])}",
        f"Imports suspeitos:    {len(relatorio['quebrados'])}",
        "",
        "── CORREÇÕES ──────────────────────────────────────────",
    ]
    for arq, mds in relatorio["mudancas"].items():
        for m in mds:
            linhas_txt.append(f"  {arq}: {m}")
    if relatorio["shims"]:
        linhas_txt += ["", "── SHIMS CRIADOS ──────────────────────────────────────"]
        for s in relatorio["shims"]:
            linhas_txt.append(f"  {s}")
    if relatorio["quebrados"]:
        linhas_txt += ["", "── IMPORTS AINDA SUSPEITOS ────────────────────────────"]
        for a, e, _ in relatorio["quebrados"][:20]:
            linhas_txt.append(f"  {a} → {e}")
    linhas_txt += ["", "=" * 60]
    saida_txt.write_text("\n".join(linhas_txt), encoding="utf-8")

    # ── resumo final ──────────────────────────────────────────────────────────
    print()
    print("✅ CONCLUÍDO!")
    print(f"   Arquivos corrigidos:  {relatorio['arquivos_alterados']}")
    print(f"   Correções aplicadas:  {relatorio['total_mudancas']}")
    print(f"   Shims criados:        {len(relatorio['shims'])}")
    print(f"   Imports suspeitos:    {len(relatorio['quebrados'])}")
    print()
    print("📁 Arquivos gerados em:")
    print(f"   {saida_zip}   ← ZIP limpo para usar no conversor")
    print(f"   {saida_rel}   ← Relatório visual")
    print(f"   {saida_txt}   ← Relatório texto")
    print()
    print("💡 Próximo passo:")
    print("   1. Abra o RELATORIO.html para ver o que foi feito")
    print("   2. Use o ZIP *-consertado.zip no conversor TSX→HTML")
    print("   3. Se ainda tiver erros, rode o mapeador (mapear-sk.py)")

if __name__ == "__main__":
    main()
