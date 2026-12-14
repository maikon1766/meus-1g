import os
import re
import pyttsx3
from pypdf import PdfReader


def limpar_e_preparar_processo(caminho_pdf, caminho_txt_saida):
    """Lê um PDF de processo, remove sujeiras (cabeçalhos, rodapés)

    e salva um arquivo de texto limpo pronto para leitura ou resumo.
    """
    print(f"Lendo o arquivo: {caminho_pdf}...")
    if not os.path.exists(caminho_pdf):
        print("Erro: Arquivo não encontrado.")
        return

    leitor = PdfReader(caminho_pdf)
    texto_total = ""

    # Extrai o texto página por página
    for i, pagina in enumerate(leitor.pages):
        texto_pagina = pagina.extract_text()
        if texto_pagina:
            texto_total += f"\n[Página {i+1}]\n" + texto_pagina

    # Padrões comuns de "sujeira" em documentos jurídicos
    sujeiras = [
        r"PODER JUDICIÁRIO",
        r"TRIBUNAL DE JUSTIÇA",
        r"COMARCA DE.*",
        r"Fl\s*\.?\s*\d+",
        r"Documento assinado digitalmente",
        r"https?://.*",
        r"Juiz de Direito:.*",
    ]

    linhas = texto_total.split("\n")
    linhas_limpas = []

    print("Limpando cabeçalhos e repetições...")
    for linha in linhas:
        linha_str = linha.strip()

        # Pula linhas muito curtas
        if len(linha_str) < 3:
            continue

        # Remove se bater com algum padrão jurídico indesejado
        remover = False
        for padrao in sujeiras:
            if re.search(padrao, linha_str, re.IGNORECASE):
                remover = True
                break

        if not remover:
            linhas_limpas.append(linha_str + "\n")

    # Salva o texto limpo
    with open(caminho_txt_saida, "w", encoding="utf-8") as f:
        f.writelines(linhas_limpas)

    print(f"Sucesso! Texto limpo salvo em: {caminho_txt_saida}")


def converter_texto_para_audio(caminho_txt, caminho_audio_mp3):
    """Converte o texto limpo do processo em Áudio (TTS - Text to Speech)

    para você ouvir enquanto faz outras coisas.
    """
    print("Iniciando conversão de Texto para Voz (TTS)...")

    if not os.path.exists(caminho_txt):
        print("Erro: Arquivo de texto não encontrado.")
        return

    with open(caminho_txt, "r", encoding="utf-8") as f:
        texto = f.read()

    # Inicializa o motor de TTS
    motor = pyttsx3.init()

    # Configurações de voz (Velocidade e Volume)
    motor.setProperty("rate", 180)  # Velocidade da fala
    motor.setProperty("volume", 1.0)  # Volume máximo (0.0 a 1.0)

    # O pyttsx3 salva diretamente em formato de áudio suportado pelo sistema
    print("Gerando áudio, aguarde...")
    motor.save_to_file(texto, caminho_audio_mp3)
    motor.runAndWait()

    print(f"Áudio gerado com sucesso: {caminho_audio_mp3}")


# --- EXEMPLO DE USO ---
if __name__ == "__main__":
    # Defina os nomes dos arquivos aqui
    pdf_entrada = "processo.pdf"
    txt_limpo = "processo_limpo.txt"
    audio_saida = "ouvir_processo.mp3"

    # 1. Limpa o PDF do processo
    # limpar_e_preparar_processo(pdf_entrada, txt_limpo)

    # 2. Transforma o texto limpo em Áudio (TTS)
    # converter_texto_para_audio(txt_limpo, audio_saida)

    print("Receita carregada e pronta para uso no terminal!")