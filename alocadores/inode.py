"""I-NODES: D endereços diretos + 1 indireto simples + 1 indireto duplo.
O i-node (4*(D+3) bytes) fica na memória, fora dos blocos simulados. Os blocos INDIRETOS
ocupam blocos do disco (tipo 'I', minúscula no mapa) e guardam listas de endereços."""
from alocadores.base import Alocador
from core.arquivo import Arquivo, Inode
from core.erros import FalhaCriacao


class INode(Alocador):
    nome = "inode"

    def __init__(self, cfg):
        super().__init__(cfg)
        self.D = cfg.diretos
        self.P = cfg.tam_bloco // cfg.tam_ponteiro      # endereços por bloco indireto

    def _alocar(self, nome, tamanho):
        D, P = self.D, self.P
        n = -(-tamanho // self.cfg.tam_bloco)
        if n > D + P + P * P:
            raise FalhaCriacao("limite", f"arquivo precisa de {n} blocos; o i-node endereça no máximo "
                               f"{D + P + P * P} (D={D}, B/p={P})")
        ind = 0
        if n > D:
            ind += 1                                                  # indireto simples
        if n > D + P:
            ind += 1 + -(-(n - D - P) // P)                           # duplo + simples do duplo
        if n + ind > self.disco.mapa_bits.livres:                     # tudo ou nada
            raise self._falta_espaco(n + ind, f" ({n} de dados + {ind} indireto(s))")

        d = self.disco

        def novo(tipo):
            b = d.mapa_bits.menor_livre()
            d.reservar(b, nome, tipo)
            if tipo == "I":
                d.conteudo[b] = []
            return b

        ino, simples_atual = Inode(), None
        for j in range(n):
            if j < D:
                ino.diretos.append(novo("D"))
            elif j < D + P:
                if j == D:
                    ino.simples = novo("I")                           # indireto ANTES do 1º dado que o usa
                d.conteudo[ino.simples].append(novo("D"))
            else:
                r = j - D - P
                if r == 0:
                    ino.duplo = novo("I")                             # duplo, depois simples, depois dado
                if r % P == 0:
                    simples_atual = novo("I")
                    d.conteudo[ino.duplo].append(simples_atual)
                d.conteudo[simples_atual].append(novo("D"))
        return Arquivo(nome, tamanho, n, inode=ino)

    def blocos_arquivo(self, arq):
        ino, d = arq.inode, self.disco
        dados, ind = list(ino.diretos), []
        if ino.simples is not None:
            ind.append(ino.simples)
            dados += d.conteudo[ino.simples]
        if ino.duplo is not None:
            ind.append(ino.duplo)
            for s in d.conteudo[ino.duplo]:
                ind.append(s)
                dados += d.conteudo[s]
        return dados, ind

    def _liberar(self, arq):
        dados, ind = self.blocos_arquivo(arq)
        todos = sorted(dados + ind)
        for b in todos:
            self.disco.liberar(b)
        return todos

    def _localizar(self, arq, offset):
        D, P, d, ino = self.D, self.P, self.disco, arq.inode
        j = offset // self.cfg.tam_bloco
        if j < D:
            b = ino.diretos[j]                                        # i-node já está na memória
        elif j < D + P:
            b = d.ler_bloco(ino.simples)[j - D]                       # lê o indireto simples
        else:
            r = j - D - P
            s = d.ler_bloco(ino.duplo)[r // P]                        # lê o duplo
            b = d.ler_bloco(s)[r % P]                                 # lê o simples
        d.ler_bloco(b)                                                # lê o dado
        return b

    def descricao(self, arq):
        ino, d = arq.inode, self.disco
        partes = [f"diretos {', '.join(map(str, ino.diretos))}"]
        if ino.simples is not None:
            partes.append(f"indireto no {ino.simples}, com {d.conteudo[ino.simples]}")
        if ino.duplo is not None:
            partes.append(f"duplo no {ino.duplo}, com {[(s, d.conteudo[s]) for s in d.conteudo[ino.duplo]]}")
        return "; ".join(partes)

    def custo_disco(self, n_dados, n_ind):
        return n_ind * self.cfg.tam_bloco

    def custo_memoria(self):
        return len(self.diretorio) * 4 * (self.D + 3)
