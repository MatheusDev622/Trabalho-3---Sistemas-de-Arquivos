"""FAT: tabela na MEMÓRIA (fora dos blocos simulados), 1 entrada por bloco do disco.
Entrada = próximo bloco, FIM ou LIVRE. Diretório: nome, tamanho, 1º bloco."""
from alocadores.base import Alocador
from core.arquivo import Arquivo

LIVRE, FIM = -2, -1


class FAT(Alocador):
    nome = "fat"

    def __init__(self, cfg):
        super().__init__(cfg)
        self.tabela = [LIVRE] * cfg.blocos

    def _alocar(self, nome, tamanho):
        n = -(-tamanho // self.cfg.tam_bloco)
        if n > self.disco.mapa_bits.livres:
            raise self._falta_espaco(n)
        ant, primeiro = None, None
        for _ in range(n):
            b = self.disco.mapa_bits.menor_livre()
            self.disco.reservar(b, nome, "D")
            self.tabela[b] = FIM
            if ant is None:
                primeiro = b
            else:
                self.tabela[ant] = b
            ant = b
        return Arquivo(nome, tamanho, n, inicio=primeiro)

    def _cadeia(self, arq):
        blocos, b = [], arq.inicio
        while b != FIM:
            blocos.append(b)
            b = self.tabela[b]
        return blocos

    def _liberar(self, arq):
        blocos = self._cadeia(arq)
        for b in blocos:
            self.tabela[b] = LIVRE
            self.disco.liberar(b)
        return blocos

    def _localizar(self, arq, offset):
        b = arq.inicio
        for _ in range(offset // self.cfg.tam_bloco):    # saltos na tabela: memória, sem custo de disco
            b = self.tabela[b]
        self.disco.ler_bloco(b)                          # só o bloco de dados é lido: 1 leitura
        return b

    def blocos_arquivo(self, arq):
        return self._cadeia(arq), []

    def custo_memoria(self):
        return self.cfg.blocos * self.cfg.tam_ponteiro   # N x p

    def verificar(self):
        super().verificar()
        assert sum(1 for e in self.tabela if e != LIVRE) == self.disco.mapa_bits.ocupados
