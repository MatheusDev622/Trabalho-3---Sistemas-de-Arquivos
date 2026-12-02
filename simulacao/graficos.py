"""Gráficos a partir dos CSV (OPCIONAL: precisa de matplotlib, pip install matplotlib).
Uso: python -m simulacao.graficos resultados/ocupacao.csv arquivos ocupacao_media mecanismo"""
import csv
import sys


def main(caminho, x, y, grupo):
    import matplotlib.pyplot as plt
    with open(caminho, encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    for g in sorted({l[grupo] for l in linhas}):
        pts = sorted((float(l[x]), float(l[y])) for l in linhas if l[grupo] == g and l[y] != "")
        plt.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", label=g)
    plt.xlabel(x); plt.ylabel(y); plt.legend(); plt.grid(True)
    plt.savefig(caminho.replace(".csv", f"_{y}.png"), dpi=150)
    print("gráfico salvo")


if __name__ == "__main__":
    main(*sys.argv[1:5])
