"""Experimentos: varia parâmetros, roda várias sementes, gera CSV (média e desvio) e tabela Markdown.
Uso:  python -m simulacao.experimentos --suite politicas --sementes 10 --saida resultados
Suítes: politicas, bloco, remocao, distribuicao, ocupacao, memoria, tudo."""
import argparse
import csv
import itertools
import os
import statistics

from core import metricas
from simulacao.carga_automatica import executar_carga, gerar_passos
from simulacao.executor import criar_alocadores
from utils.configuracao import Config

BASE = dict(blocos=16384, tam_bloco=512, tam_ponteiro=4, diretos=12, arquivos=1000, tam_min=1024,
            tam_max=32768, distribuicao="uniforme", prob_remocao=0.4, politica="first", compactacao="nao")
DISCO_BYTES = 16384 * 512
CHAVES = ["ocupacao", "falhas_espaco", "falhas_frag", "buracos", "maior_buraco", "frag_interna", "disco_loc",
          "memoria", "esp_medio", "esp_max", "leit_medio", "leit_max", "blocos_movidos", "ocup_primeira_frag"]


def rodar_uma(cfg):
    """Uma carga completa (mesmos passos nos mecanismos pedidos). Devolve {mecanismo: métricas}."""
    passos, res = gerar_passos(cfg), {}
    for nome, a in criar_alocadores(cfg).items():
        executar_carga(a, passos, cfg.prob_remocao)
        res[nome] = metricas.calcular(a, cfg.semente)
    return res


def experimento(base, variacoes, sementes):
    linhas = []
    for var in variacoes:
        amostras = {}
        for s in sementes:
            cfg = Config(**{**base, **var, "semente": s})
            cfg.validar()
            for mec, m in rodar_uma(cfg).items():
                amostras.setdefault(mec, []).append(m)
        for mec, lst in amostras.items():
            linha = {**var, "mecanismo": mec, "sementes": len(lst)}
            for k in CHAVES:
                v = [m[k] for m in lst if m[k] is not None]
                linha[k + "_media"] = statistics.mean(v) if v else ""
                linha[k + "_dp"] = statistics.stdev(v) if len(v) > 1 else 0.0 if v else ""
            linhas.append(linha)
    return linhas


def grade(**eixos):
    return [dict(zip(eixos, vals)) for vals in itertools.product(*eixos.values())]


def suites():
    contig = {"metodo": "contigua"}
    return {
        "politicas": [{**contig, **g} for g in grade(politica=["first", "best", "worst"],
                                                      compactacao=["nao", "sim"], arquivos=[200, 600, 1000, 2000])],
        "bloco": [{"metodo": "todos", "tam_bloco": b, "blocos": DISCO_BYTES // b} for b in (512, 1024, 4096)],
        "remocao": [{"metodo": "todos", "prob_remocao": p} for p in (0.2, 0.4, 0.6)],
        "distribuicao": [{"metodo": "todos", **g} for g in grade(distribuicao=["uniforme", "pequenos"], diretos=[4, 12])],
        "ocupacao": [{"metodo": "todos", "arquivos": n} for n in range(200, 2001, 200)],
        "memoria": [{"metodo": "todos", "blocos": n, "arquivos": 300} for n in (1024, 4096, 16384)],
    }


def salvar(nome, linhas, pasta):
    os.makedirs(pasta, exist_ok=True)
    campos = list(dict.fromkeys(k for l in linhas for k in l))
    with open(os.path.join(pasta, nome + ".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)
    # tabela Markdown resumida (copiar para o relatório)
    var = [c for c in campos if not c.endswith(("_media", "_dp")) and c != "sementes"]
    cols = ["ocupacao_media", "falhas_frag_media", "falhas_espaco_media", "maior_buraco_media",
            "frag_interna_media", "disco_loc_media", "memoria_media", "leit_medio_media", "blocos_movidos_media"]
    f2 = lambda v: f"{v:.2f}" if isinstance(v, float) else str(v)
    md = ["| " + " | ".join(var + cols) + " |", "|" + "---|" * (len(var) + len(cols))]
    md += ["| " + " | ".join(f2(l.get(c, "")) for c in var + cols) + " |" for l in linhas]
    with open(os.path.join(pasta, nome + ".md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", default="politicas")
    ap.add_argument("--sementes", type=int, default=10)
    ap.add_argument("--saida", default="resultados")
    args = ap.parse_args()
    todas = suites()
    nomes = list(todas) if args.suite == "tudo" else [args.suite]
    for n in nomes:
        print(f"suite {n}: {len(todas[n])} configuracoes x {args.sementes} sementes ...")
        salvar(n, experimento(BASE, todas[n], range(1, args.sementes + 1)), args.saida)
    print(f"CSV e tabelas Markdown em ./{args.saida}/")


if __name__ == "__main__":
    main()
