# -*- coding: utf-8 -*-
# Estúdio de Histórias — vozes da Microsoft para "Exemplo: a foto que salvou a aposentadoria"
# Gera um arquivo MP3 por cena (cena-01.mp3, cena-02.mp3...). Grátis, precisa de internet.
#
# NO PC (Windows):  abra o Prompt de Comando nesta pasta e digite:
#     pip install edge-tts
#     python Exemplo-a-foto-que-salvou-a-aposentadoria-vozes.py
# NO CELULAR (Termux):
#     pkg install python  (só da primeira vez)
#     pip install edge-tts  (só da primeira vez)
#     termux-setup-storage  (só da primeira vez)
#     python ~/storage/downloads/Exemplo-a-foto-que-salvou-a-aposentadoria-vozes.py
# Depois, no app: 🎙️ Voz → 📂 Trazer as vozes (todas de uma vez).
import asyncio, json, os
try:
    import edge_tts
except ImportError:
    print("Falta instalar: pip install edge-tts"); raise SystemExit(1)

VOZ = "pt-BR-FranciscoNeural"
VELOCIDADE = "+0%"
TOM = "+0Hz"
CENAS = json.loads(r"""["Ela trabalhou cinquenta anos na ro\u00e7a... e o INSS disse que n\u00e3o tinha prova.","Dona Rosa nunca teve carteira assinada. O trabalho dela estava nas m\u00e3os... n\u00e3o no papel.","Sem documento, o pedido foi negado. Parecia o fim da linha.","At\u00e9 que a filha achou uma foto antiga da colheita... com a data escrita atr\u00e1s.","A foto virou prova. E o juiz reconheceu o direito dela.","Guarde fotos e pap\u00e9is antigos. Eles podem valer uma aposentadoria. Siga para a pr\u00f3xima hist\u00f3ria."]""")

def pasta_saida():
    base = os.path.expanduser("~/storage/downloads")
    if not os.path.isdir(base):
        base = os.path.dirname(os.path.abspath(__file__))
    p = os.path.join(base, "vozes-Exemplo-a-foto-que-salvou-a-aposentadoria")
    os.makedirs(p, exist_ok=True)
    return p

async def main():
    p = pasta_saida()
    for i, texto in enumerate(CENAS, 1):
        arq = os.path.join(p, "cena-%02d.mp3" % i)
        print("Cena %d de %d..." % (i, len(CENAS)))
        await edge_tts.Communicate(texto, VOZ, rate=VELOCIDADE, pitch=TOM).save(arq)
    print("\nPronto! Os audios estao na pasta:", p)

asyncio.run(main())
