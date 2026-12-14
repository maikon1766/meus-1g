#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SK Jurídico — Mapeador de Rotas e APIs
Lê o ZIP do projeto e gera:
  • rotas-do-manual.json  → para usar no conversor
  • MAPA-VISUAL.html      → relatório visual completo
  • ROTAS.txt             → lista simples para consulta
"""

import os, re, json, zipfile, sys
from pathlib import Path
from datetime import datetime

# ─── configuração ────────────────────────────────────────────────────────────

PASTA_SAIDA = Path.home() / "Downloads" / "sk-mapa"

# rotas conhecidas do manual v1.7.0
ROTAS_MANUAL = [
    {"rota": "/",               "arquivo": "legal-assistant",   "nome": "Assistente Principal",    "icone": "⚖️"},
    {"rota": "/templates",      "arquivo": "templates-juridicos","nome": "Templates Jurídicos",     "icone": "📋"},
    {"rota": "/prazos",         "arquivo": "prazos",            "nome": "Prazos Processuais",       "icone": "📅"},
    {"rota": "/jurisprudencia", "arquivo": "jurisprudencia",    "nome": "Jurisprudência",           "icone": "🔍"},
    {"rota": "/colaborativo",   "arquivo": "colaborativo",      "nome": "Modo Colaborativo",        "icone": "👥"},
    {"rota": "/assinatura",     "arquivo": "assinatura",        "nome": "Assinatura Digital",       "icone": "✍️"},
    {"rota": "/pje",            "arquivo": "pje",               "nome": "Portal PJe",               "icone": "⚖️"},
    {"rota": "/ementas",        "arquivo": "ementas",           "nome": "Biblioteca de Ementas",    "icone": "📚"},
    {"rota": "/historico",      "arquivo": "historico",         "nome": "Histórico de IA",          "icone": "🕐"},
    {"rota": "/codigo",         "arquivo": "codigo",            "nome": "Assistente de Código",     "icone": "💻"},
    {"rota": "/configuracoes",  "arquivo": "configuracoes",     "nome": "Configurações",            "icone": "⚙️"},
]

# APIs conhecidas do manual
APIS_MANUAL = [
    # saúde
    {"rota": "/api/health",                         "metodo": "GET",    "descricao": "Status do servidor"},
    {"rota": "/api/status",                         "metodo": "GET",    "descricao": "Status detalhado"},
    # IA
    {"rota": "/api/ai/stream",                      "metodo": "POST",   "descricao": "Gerar documento (SSE)"},
    {"rota": "/api/ai/refine",                      "metodo": "POST",   "descricao": "Refinar via chat"},
    {"rota": "/api/ai/models",                      "metodo": "POST",   "descricao": "Listar modelos"},
    # prazos
    {"rota": "/api/prazos",                         "metodo": "GET",    "descricao": "Listar prazos"},
    {"rota": "/api/prazos/:id",                     "metodo": "PUT",    "descricao": "Atualizar prazo"},
    {"rota": "/api/prazos/:id/status",              "metodo": "PUT",    "descricao": "Marcar cumprido"},
    {"rota": "/api/prazos/alertas",                 "metodo": "GET",    "descricao": "Prazos vencendo em 48h"},
    {"rota": "/api/prazos/fcm/token",               "metodo": "POST",   "descricao": "Registrar token FCM"},
    # colaborativo
    {"rota": "/api/collab/rooms",                   "metodo": "GET",    "descricao": "Listar salas"},
    {"rota": "/api/collab/rooms/:id",               "metodo": "GET",    "descricao": "Estado da sala"},
    {"rota": "/api/collab/rooms/:id/join",          "metodo": "POST",   "descricao": "Entrar na sala"},
    {"rota": "/api/collab/rooms/:id/update",        "metodo": "POST",   "descricao": "Atualizar documento"},
    {"rota": "/api/collab/rooms/:id/events",        "metodo": "GET",    "descricao": "SSE stream"},
    {"rota": "/api/collab/rooms/:id/history",       "metodo": "GET",    "descricao": "Histórico de versões"},
    {"rota": "/api/collab/rooms/:id/leave",         "metodo": "DELETE", "descricao": "Sair da sala"},
    # assinatura
    {"rota": "/api/assinatura/hash",                "metodo": "POST",   "descricao": "Gerar hash SHA-256"},
    {"rota": "/api/assinatura/assinar",             "metodo": "POST",   "descricao": "Assinar documento"},
    {"rota": "/api/assinatura",                     "metodo": "GET",    "descricao": "Listar assinados"},
    {"rota": "/api/assinatura/:id/status",          "metodo": "GET",    "descricao": "Status da assinatura"},
    # pje
    {"rota": "/api/pje/config",                     "metodo": "GET",    "descricao": "Config PJe"},
    {"rota": "/api/pje/auth",                       "metodo": "POST",   "descricao": "Autenticar PJe"},
    {"rota": "/api/pje/processos/:numero",          "metodo": "GET",    "descricao": "Consultar processo"},
    {"rota": "/api/pje/processos/:numero/peticionar","metodo": "POST",  "descricao": "Peticionar"},
    # jurisprudência
    {"rota": "/api/jurisprudencia/buscar",          "metodo": "POST",   "descricao": "Buscar todos tribunais"},
    {"rota": "/api/jurisprudencia/datajud",         "metodo": "POST",   "descricao": "Buscar DataJud CNJ"},
    {"rota": "/api/jurisprudencia/stf",             "metodo": "POST",   "descricao": "Buscar STF"},
    {"rota": "/api/jurisprudencia/stj",             "metodo": "POST",   "descricao": "Buscar STJ"},
    {"rota": "/api/jurisprudencia/tst",             "metodo": "POST",   "descricao": "Buscar TST"},
    # conteúdo
    {"rota": "/api/ementas",                        "metodo": "GET",    "descricao": "Listar ementas"},
    {"rota": "/api/prompt-templates",               "metodo": "GET",    "descricao": "Listar templates de prompt"},
    {"rota": "/api/doc-templates",                  "metodo": "GET",    "descricao": "Listar templates de documento"},
    {"rota": "/api/ai-history",                     "metodo": "GET",    "descricao": "Histórico de gerações"},
    # upload e exportação
    {"rota": "/api/upload",                         "metodo": "POST",   "descricao": "Upload de arquivo"},
    {"rota": "/api/export/docx",                    "metodo": "POST",   "descricao": "Exportar DOCX"},
    {"rota": "/api/extra/drive-upload",             "metodo": "POST",   "descricao": "Enviar ao Google Drive"},
    # configurações
    {"rota": "/api/settings/:key",                  "metodo": "GET",    "descricao": "Ler configuração"},
    {"rota": "/api/config",                         "metodo": "GET",    "descricao": "Config geral"},
    {"rota": "/api/config/template",                "metodo": "POST",   "descricao": "Salvar template config"},
]

# ─── padrões para busca nos arquivos ─────────────────────────────────────────

RE_ROTA_COD = re.compile(
    r'''(?:path|route|href|to)\s*[:=]\s*[`"'](\s*/[^`"'\s]{1,80})[`"']''',
    re.IGNORECASE
)
RE_API_FETCH = re.compile(
    r'''(?:fetch|axios\.[a-z]+|api\.[a-z]+)\s*\(\s*[`"'](\s*/api/[^`"'\s?#]{2,80})[`"']''',
    re.IGNORECASE
)
RE_API_STR = re.compile(r'''[`"'](/api/[^`"'\s?#]{2,80})[`"']''')
RE_IMPORT   = re.compile(r'''(?:import|from)\s+[`"']([^`"']+)[`"']''')
RE_DEPEND   = re.compile(r'''"([^"@][^"]*)":\s*"[^"]*"''')

EXTS_COD  = {".tsx", ".ts", ".jsx", ".js", ".mjs"}
EXTS_CONF = {".json", ".toml", ".yaml", ".yml", ".env", ".md"}
IGNORAR   = {"node_modules", ".git", "dist", "build", ".cache", "__pycache__"}

# ─── leitura do ZIP ───────────────────────────────────────────────────────────

def ler_zip(caminho_zip: str) -> dict:
    """Lê todos os arquivos relevantes do ZIP e retorna dicionário path→conteúdo."""
    arquivos = {}
    with zipfile.ZipFile(caminho_zip, "r") as z:
        nomes = z.namelist()

        # detectar pasta raiz comum
        raiz = ""
        if nomes:
            partes = nomes[0].split("/")
            if len(partes) > 1:
                candidato = partes[0] + "/"
                if all(n.startswith(candidato) or n == partes[0] for n in nomes):
                    raiz = candidato

        for nome in nomes:
            # pular pastas ignoradas
            partes = nome.replace(raiz, "", 1).split("/")
            if any(p in IGNORAR for p in partes):
                continue
            if nome.endswith("/"):
                continue

            ext = Path(nome).suffix.lower()
            if ext not in EXTS_COD and ext not in EXTS_CONF:
                continue

            caminho_rel = nome[len(raiz):]
            try:
                conteudo = z.read(nome).decode("utf-8", errors="replace")
                arquivos[caminho_rel] = conteudo
            except Exception:
                pass

    return arquivos

# ─── análise dos arquivos ─────────────────────────────────────────────────────

def analisar(arquivos: dict) -> dict:
    """Analisa todos os arquivos e coleta informações."""

    resultado = {
        "total_arquivos":   len(arquivos),
        "arquivos_codigo":  [],
        "telas_encontradas":[],
        "telas_faltando":   [],
        "apis_encontradas": [],
        "apis_faltando":    [],
        "rotas_no_codigo":  set(),
        "apis_no_codigo":   set(),
        "imports_externos": set(),
        "dependencias":     set(),
        "tem_replit":       [],
        "tem_banco":        [],
        "tem_local_mode":   [],
        "erros_suspeitos":  [],
    }

    cods = {k: v for k, v in arquivos.items() if Path(k).suffix.lower() in EXTS_COD}
    resultado["arquivos_codigo"] = sorted(cods.keys())

    # verificar telas do manual
    for r in ROTAS_MANUAL:
        encontrado = next((k for k in cods if r["arquivo"] in k), None)
        if encontrado:
            resultado["telas_encontradas"].append({**r, "arquivo_real": encontrado})
        else:
            resultado["telas_faltando"].append(r)

    # varrer código
    for caminho, conteudo in cods.items():
        # rotas no código
        for m in RE_ROTA_COD.finditer(conteudo):
            r = m.group(1).strip()
            if not r.startswith("/api"):
                resultado["rotas_no_codigo"].add(r)

        # chamadas de API
        for m in RE_API_FETCH.finditer(conteudo):
            resultado["apis_no_codigo"].add(m.group(1).strip())
        for m in RE_API_STR.finditer(conteudo):
            resultado["apis_no_codigo"].add(m.group(1).strip())

        # imports externos
        for m in RE_IMPORT.finditer(conteudo):
            imp = m.group(1)
            if not imp.startswith(".") and not imp.startswith("@/") and not imp.startswith("~/"):
                pkg = imp.split("/")[0] if not imp.startswith("@") else "/".join(imp.split("/")[:2])
                resultado["imports_externos"].add(pkg)

        # referências Replit
        if "REPLIT" in conteudo or "AI_INTEGRATIONS" in conteudo:
            resultado["tem_replit"].append(caminho)

        # banco de dados
        if "DATABASE_URL" in conteudo or "drizzle" in conteudo.lower() or "postgres" in conteudo.lower():
            resultado["tem_banco"].append(caminho)

        # modo local
        if "LOCAL_MODE" in conteudo or "ELECTRON_MODE" in conteudo:
            resultado["tem_local_mode"].append(caminho)

        # erros suspeitos (imports que provavelmente vão falhar)
        for m in RE_IMPORT.finditer(conteudo):
            imp = m.group(1)
            if imp.startswith("."):
                # import relativo — verificar se existe
                base = Path(caminho).parent / imp
                existe = any(
                    arquivos.get(str(base) + e) or arquivos.get(str(base / "index") + e)
                    for e in ["", ".tsx", ".ts", ".jsx", ".js"]
                )
                if not existe:
                    resultado["erros_suspeitos"].append(f"{caminho} → {imp}")

    # verificar APIs do manual
    for api in APIS_MANUAL:
        # verificar se algum arquivo chama essa rota
        padrao = api["rota"].replace("/:id", "/").replace("/:numero", "/").replace("/:key", "/")
        base = padrao.rstrip("/")
        encontrada = any(base in a for a in resultado["apis_no_codigo"])
        if encontrada:
            resultado["apis_encontradas"].append(api)
        else:
            resultado["apis_faltando"].append(api)

    # dependências do package.json
    pkg = arquivos.get("package.json") or arquivos.get("client/package.json")
    if pkg:
        try:
            dados = json.loads(pkg)
            for secao in ("dependencies", "devDependencies"):
                for dep in dados.get(secao, {}):
                    resultado["dependencias"].add(dep)
        except Exception:
            for m in RE_DEPEND.finditer(pkg):
                resultado["dependencias"].add(m.group(1))

    # converter sets para listas ordenadas
    resultado["rotas_no_codigo"]  = sorted(resultado["rotas_no_codigo"])
    resultado["apis_no_codigo"]   = sorted(resultado["apis_no_codigo"])
    resultado["imports_externos"] = sorted(resultado["imports_externos"])
    resultado["dependencias"]     = sorted(resultado["dependencias"])

    return resultado

# ─── gerar JSON ───────────────────────────────────────────────────────────────

def gerar_json(resultado: dict) -> str:
    saida = {
        "versao": "1.7.0",
        "gerado_em": datetime.now().isoformat(),
        "resumo": {
            "total_arquivos":        resultado["total_arquivos"],
            "arquivos_codigo":       len(resultado["arquivos_codigo"]),
            "telas_encontradas":     len(resultado["telas_encontradas"]),
            "telas_faltando":        len(resultado["telas_faltando"]),
            "apis_no_codigo":        len(resultado["apis_no_codigo"]),
            "imports_externos":      len(resultado["imports_externos"]),
            "tem_referencias_replit":len(resultado["tem_replit"]) > 0,
            "erros_suspeitos":       len(resultado["erros_suspeitos"]),
        },
        "telas": [
            {
                "rota":        t["rota"],
                "nome":        t["nome"],
                "icone":       t["icone"],
                "arquivo_real":t["arquivo_real"],
                "status":      "encontrada",
            }
            for t in resultado["telas_encontradas"]
        ] + [
            {
                "rota":   t["rota"],
                "nome":   t["nome"],
                "icone":  t["icone"],
                "status": "faltando",
            }
            for t in resultado["telas_faltando"]
        ],
        "apis_manual":    APIS_MANUAL,
        "apis_no_codigo": resultado["apis_no_codigo"],
        "rotas_no_codigo":resultado["rotas_no_codigo"],
        "dependencias":   resultado["dependencias"],
        "alertas": {
            "arquivos_com_replit":    resultado["tem_replit"],
            "arquivos_com_banco":     resultado["tem_banco"][:10],
            "arquivos_com_local_mode":resultado["tem_local_mode"],
            "imports_quebrados":      resultado["erros_suspeitos"][:20],
        },
    }
    return json.dumps(saida, ensure_ascii=False, indent=2)

# ─── gerar HTML visual ────────────────────────────────────────────────────────

def gerar_html(resultado: dict, nome_zip: str) -> str:
    def esc(s): return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

    def linha_tela(t, encontrada):
        cor = "vd" if encontrada else "vm"
        st  = "✅ encontrada" if encontrada else "❌ faltando"
        arq = esc(t.get("arquivo_real", t["arquivo"])) if encontrada else "—"
        return (f'<tr><td>{esc(t["icone"])} {esc(t["nome"])}</td>'
                f'<td><code>{esc(t["rota"])}</code></td>'
                f'<td><code>{arq}</code></td>'
                f'<td><span class="tag tag-{cor}">{st}</span></td></tr>')

    def linha_api(api):
        base = api["rota"].replace("/:id","/").replace("/:numero","/").replace("/:key","/").rstrip("/")
        tem  = any(base in a for a in resultado["apis_no_codigo"])
        cor  = "vd" if tem else "am"
        st   = "✅ chamada" if tem else "⚠️ não chamada"
        return (f'<tr><td><code>{esc(api["rota"])}</code></td>'
                f'<td><span class="tag tag-am">{esc(api["metodo"])}</span></td>'
                f'<td>{esc(api["descricao"])}</td>'
                f'<td><span class="tag tag-{cor}">{st}</span></td></tr>')

    telas_enc = "".join(linha_tela(t, True)  for t in resultado["telas_encontradas"])
    telas_fal = "".join(linha_tela(t, False) for t in resultado["telas_faltando"])
    apis_lin  = "".join(linha_api(a)         for a in APIS_MANUAL)

    alertas = ""
    if resultado["tem_replit"]:
        alertas += f'<div class="alerta am">⚠️ <b>{len(resultado["tem_replit"])} arquivo(s)</b> com referências Replit — o conversor já remove automaticamente.<br><small>{esc(", ".join(resultado["tem_replit"][:5]))}</small></div>'
    if resultado["erros_suspeitos"]:
        alertas += f'<div class="alerta am">⚠️ <b>{len(resultado["erros_suspeitos"])} import(s)</b> que podem não ser encontrados:<br><small>{esc(chr(10).join(resultado["erros_suspeitos"][:8]))}</small></div>'
    if not alertas:
        alertas = '<div class="alerta vd">✅ Nenhum alerta crítico encontrado.</div>'

    deps_html = ""
    deps_prob = {"tw-animate-css","typescript","vaul","vite-plugin-singlefile","vite","wouter","zod","electron"}
    for d in resultado["dependencias"]:
        cor = "vm" if d in deps_prob else "mu"
        deps_html += f'<span class="dep dep-{cor}">{esc(d)}</span> '

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mapa SK Jurídico — {esc(nome_zip)}</title>
<style>
body{{font:15px/1.6 system-ui,sans-serif;max-width:960px;margin:0 auto;padding:14px 16px 48px;color:#1f2330;background:#fffdf8}}
h1{{font-size:22px;margin:4px 0}}h2{{border-bottom:2px solid #e3ddc8;padding-bottom:4px;margin-top:24px}}
.mu{{color:#6b7280;font-size:13px}}
table{{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0}}
td,th{{border:1px solid #e3ddc8;padding:7px 9px;vertical-align:top;text-align:left}}
th{{background:#2563eb;color:#fff}}tr:hover{{background:#faf6e8}}
code{{background:#f1ede0;padding:1px 5px;border-radius:4px;font:13px ui-monospace,monospace;overflow-wrap:anywhere}}
.tag{{display:inline-block;font-size:11px;padding:2px 7px;border-radius:20px;font-weight:600}}
.tag-vd{{background:#dcfce7;color:#15803d}}.tag-vm{{background:#fee2e2;color:#b91c1c}}
.tag-am{{background:#fef9c3;color:#a16207}}.tag-az{{background:#dbeafe;color:#1d4ed8}}
.alerta{{padding:10px 14px;border-radius:8px;margin:8px 0;font-size:14px}}
.alerta.am{{background:#fef9c3;border-left:4px solid #a16207}}
.alerta.vd{{background:#dcfce7;border-left:4px solid #15803d}}
.resumo{{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:8px;margin:10px 0}}
.card{{background:#fff;border:1px solid #e3ddc8;border-radius:10px;padding:12px;text-align:center}}
.card b{{display:block;font-size:28px;color:#2563eb}}.card span{{font-size:12px;color:#6b7280}}
.dep{{display:inline-block;font-size:12px;padding:2px 8px;border-radius:20px;margin:2px;background:#f1ede0;color:#374151}}
.dep-vm{{background:#fee2e2;color:#b91c1c}}.dep-mu{{background:#f1ede0;color:#374151}}
</style>
</head>
<body>
<h1>🗺️ Mapa SK Jurídico IA</h1>
<p class="mu">Arquivo: <b>{esc(nome_zip)}</b> · Gerado em: {datetime.now().strftime("%d/%m/%Y %H:%M")} · v1.7.0</p>

<h2>📊 Resumo</h2>
<div class="resumo">
  <div class="card"><b>{resultado["total_arquivos"]}</b><span>arquivos totais</span></div>
  <div class="card"><b>{len(resultado["arquivos_codigo"])}</b><span>arquivos de código</span></div>
  <div class="card"><b>{len(resultado["telas_encontradas"])}</b><span>telas encontradas</span></div>
  <div class="card"><b>{len(resultado["telas_faltando"])}</b><span>telas faltando</span></div>
  <div class="card"><b>{len(resultado["apis_no_codigo"])}</b><span>APIs no código</span></div>
  <div class="card"><b>{len(resultado["erros_suspeitos"])}</b><span>imports suspeitos</span></div>
</div>

<h2>⚠️ Alertas</h2>
{alertas}

<h2>🧭 Telas ({len(ROTAS_MANUAL)} do manual)</h2>
<table>
<tr><th>Tela</th><th>Rota</th><th>Arquivo</th><th>Status</th></tr>
{telas_enc}{telas_fal}
</table>

<h2>🔌 APIs do manual ({len(APIS_MANUAL)} rotas)</h2>
<table>
<tr><th>Rota</th><th>Método</th><th>Descrição</th><th>No código</th></tr>
{apis_lin}
</table>

<h2>📦 Dependências detectadas</h2>
<p class="mu">Vermelhas = podem causar problema fora do Replit</p>
<div>{deps_html or "<span class='mu'>nenhuma detectada</span>"}</div>

<h2>📂 Arquivos de código ({len(resultado["arquivos_codigo"])})</h2>
<details><summary>Ver lista completa</summary>
<div style="column-count:2;font-size:12px;margin-top:8px">
{"".join(f"<div><code>{esc(a)}</code></div>" for a in resultado["arquivos_codigo"])}
</div></details>

</body></html>"""

# ─── gerar TXT ────────────────────────────────────────────────────────────────

def gerar_txt(resultado: dict, nome_zip: str) -> str:
    linhas = [
        "=" * 60,
        "SK JURÍDICO — MAPA DE ROTAS E APIs",
        f"Arquivo: {nome_zip}",
        f"Gerado:  {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        "=" * 60,
        "",
        f"TOTAL DE ARQUIVOS: {resultado['total_arquivos']}",
        f"ARQUIVOS DE CÓDIGO: {len(resultado['arquivos_codigo'])}",
        "",
        "── TELAS ENCONTRADAS ──────────────────────────────────",
    ]
    for t in resultado["telas_encontradas"]:
        linhas.append(f"  ✅ {t['rota']:25} → {t['arquivo_real']}")
    linhas.append("")
    linhas.append("── TELAS FALTANDO ─────────────────────────────────────")
    for t in resultado["telas_faltando"]:
        linhas.append(f"  ❌ {t['rota']:25} ({t['nome']})")
    linhas.append("")
    linhas.append("── APIs NO CÓDIGO ─────────────────────────────────────")
    for a in resultado["apis_no_codigo"]:
        linhas.append(f"  {a}")
    linhas.append("")
    if resultado["tem_replit"]:
        linhas.append("── ALERTAS REPLIT ─────────────────────────────────────")
        for f in resultado["tem_replit"]:
            linhas.append(f"  ⚠️  {f}")
        linhas.append("")
    linhas.append("=" * 60)
    return "\n".join(linhas)

# ─── principal ────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("SK Jurídico — Mapeador de Rotas e APIs v1.7.0")
    print("=" * 60)

    # encontrar ZIP
    zip_path = None

    # 1. argumento da linha de comando
    if len(sys.argv) > 1 and sys.argv[1].endswith(".zip"):
        zip_path = sys.argv[1]

    # 2. procurar em Downloads
    if not zip_path:
        downloads = Path.home() / "Downloads"
        candidatos = sorted(downloads.glob("sk-juridico*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
        if candidatos:
            zip_path = str(candidatos[0])
            print(f"ZIP encontrado: {zip_path}")

    # 3. pedir ao usuário
    if not zip_path:
        zip_path = input("\nCaminho do ZIP do projeto: ").strip().strip('"').strip("'")

    if not zip_path or not Path(zip_path).exists():
        print("❌ Arquivo não encontrado.")
        sys.exit(1)

    nome_zip = Path(zip_path).name
    print(f"\n📂 Lendo: {nome_zip}")

    # ler e analisar
    arquivos = ler_zip(zip_path)
    print(f"   {len(arquivos)} arquivo(s) carregado(s)")

    resultado = analisar(arquivos)

    # criar pasta de saída
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)

    # salvar arquivos
    arq_json = PASTA_SAIDA / "rotas-do-manual.json"
    arq_html = PASTA_SAIDA / "MAPA-VISUAL.html"
    arq_txt  = PASTA_SAIDA / "ROTAS.txt"

    arq_json.write_text(gerar_json(resultado),               encoding="utf-8")
    arq_html.write_text(gerar_html(resultado, nome_zip),     encoding="utf-8")
    arq_txt .write_text(gerar_txt(resultado, nome_zip),      encoding="utf-8")

    # resumo no terminal
    print()
    print("✅ CONCLUÍDO!")
    print(f"   Telas encontradas:  {len(resultado['telas_encontradas'])}/{len(ROTAS_MANUAL)}")
    print(f"   Telas faltando:     {len(resultado['telas_faltando'])}")
    print(f"   APIs no código:     {len(resultado['apis_no_codigo'])}")
    print(f"   Imports suspeitos:  {len(resultado['erros_suspeitos'])}")
    if resultado["tem_replit"]:
        print(f"   ⚠️  Referências Replit: {len(resultado['tem_replit'])} arquivo(s)")
    print()
    print("📁 Arquivos salvos em:")
    print(f"   {arq_json}")
    print(f"   {arq_html}")
    print(f"   {arq_txt}")
    print()
    print("💡 Próximo passo: abra o MAPA-VISUAL.html no navegador")
    print("   e use o rotas-do-manual.json no conversor TSX→HTML.")

if __name__ == "__main__":
    main()
