"""Simulador de alocação de arquivos.  Uso:  python main.py setup.txt   (-i para modo interativo)"""
import os
import sys

from core import metricas
from simulacao.carga_automatica import executar_carga, gerar_passos
from simulacao.executor import criar_alocadores, executar_comando
from core.erros import SimErro
from utils.configuracao import ler_setup


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    interativo = "-i" in argv
    args = [a for a in argv[1:] if a != "-i"]
    caminho = args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.txt")
    try:
        cfg, comandos = ler_setup(caminho)
    except (OSError, SimErro) as e:
        print(f"Erro ao ler o setup: {e}")
        return 1
    print(f"Setup: {caminho}\n{cfg}\n")

    alocs = criar_alocadores(cfg)
    if comandos:
        print("=== Comandos manuais ===")
        for linha in comandos:
            print(f"> {linha}")
            executar_comando(alocs, linha)
    if interativo:
        print("\nModo interativo (linha vazia ou 'sair' encerra).")
        while True:
            try:
                linha = input("> ").strip()
            except EOFError:
                break
            if not linha or linha.lower() == "sair":
                break
            executar_comando(alocs, linha)

    if cfg.arquivos > 0:                                   # carga: SEMPRE em discos novos e vazios
        print(f"\n=== Carga automática: {cfg.arquivos} tentativas, semente {cfg.semente}, "
              f"distribuição {cfg.distribuicao}, prob_remocao {cfg.prob_remocao} ===")
        passos = gerar_passos(cfg)                         # mesma sequência para todos
        novos = criar_alocadores(cfg)
        res = {}
        for nome, a in novos.items():
            linha = executar_carga(a, passos, cfg.prob_remocao)
            a.verificar()
            res[nome] = metricas.calcular(a, cfg.semente)
            pf = res[nome]["ocup_primeira_frag"]
            if pf is not None:
                print(f"[{nome}] 1ª falha por fragmentação externa com ocupação {pf*100:.1f}%")
        print()
        print(metricas.tabela(res))
        if cfg.blocos <= 256:
            print()
            for nome, a in novos.items():
                print(f"{nome:<10} {a.disco.mapa()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
