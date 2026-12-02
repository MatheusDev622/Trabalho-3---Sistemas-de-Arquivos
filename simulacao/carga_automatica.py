"""Carga automática reproduzível. A lista de passos é gerada UMA vez (random.Random(semente)),
sem depender do resultado de nenhuma criação; os 4 mecanismos executam exatamente os mesmos passos."""
import random
from dataclasses import dataclass

from core.erros import FalhaCriacao


@dataclass
class Passo:
    nome: str
    tamanho: int
    u_remocao: float     # u1: remove após esta tentativa se u1 < prob_remocao
    u_escolha: float     # u2: índice do removido = floor(u2 * existentes)


def gerar_passos(cfg):
    rng = random.Random(cfg.semente)
    passos = []
    for i in range(cfg.arquivos):
        u, u1, u2 = rng.random(), rng.random(), rng.random()   # ordem fixa de sorteio
        x = u ** 3 if cfg.distribuicao == "pequenos" else u    # u^3 => muitos pequenos, poucos grandes
        tam = max(1, int(cfg.tam_min + x * (cfg.tam_max - cfg.tam_min)))
        passos.append(Passo(f"f{i}", tam, u1, u2))
    return passos


def executar_carga(aloc, passos, prob_remocao, n_pontos=50):
    """Aplica os passos. Devolve a linha do tempo [(tentativa, ocupação, nº buracos, maior buraco)]."""
    existentes, linha, intervalo = [], [], max(1, len(passos) // n_pontos)
    for i, p in enumerate(passos, 1):
        try:
            aloc.criar(p.nome, p.tamanho)
            existentes.append(p.nome)                      # ordem de criação
        except FalhaCriacao:
            pass                                           # já contabilizada no alocador
        if p.u_remocao < prob_remocao and existentes:
            aloc.remover(existentes.pop(int(p.u_escolha * len(existentes))))
        if i % intervalo == 0 or i == len(passos):
            t = aloc.disco.mapa_bits.trechos_livres()
            linha.append((i, aloc.ocupacao(), len(t), max((c for _, c in t), default=0)))
    return linha
