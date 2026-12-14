# arquivo: receitas/_rodar.py — chamado pelo Mini SK: python receitas/_rodar.py NOME [projeto|arquivo CAMINHO...]
import os, sys, json, runpy
aqui = os.getcwd()
os.environ["SK_DOWN"] = os.path.join(aqui, "saida"); os.makedirs(os.environ["SK_DOWN"], exist_ok=True)
nome, modo = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "")
if modo == "projeto": os.environ["SK_ESCOLHIDOS"] = json.dumps([os.path.join(aqui, "_")])
elif modo == "arquivo": os.environ["SK_ESCOLHIDOS"] = json.dumps([os.path.abspath(x) for x in sys.argv[3:]])
sys.argv = [nome + ".py"] + [os.path.abspath(x) for x in sys.argv[3:]] if modo == "arquivo" else [nome + ".py"]
print("▶ Receita:", nome, "| entrada:", modo or "(ela pergunta)", "| resultado vai para a pasta saida/ do projeto")
try:
    runpy.run_path(os.path.join(aqui, "receitas", nome + ".py"), run_name="__main__")
except SystemExit:
    pass
print("\n📥 Pronto. No Mini SK toque em ⬆ Trazer o resultado (pasta saida/).")
