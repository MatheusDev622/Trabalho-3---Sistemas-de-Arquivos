"""Lista ENCADEADA: o ponteiro 'próximo' fica DENTRO do bloco (p bytes de cada bloco).
Cada bloco guarda B-p bytes úteis. Diretório: nome, tamanho, 1º bloco, nº de blocos."""
from alocadores.base import Alocador
from core.arquivo import Arquivo


class Encadeado(Alocador):
    nome = "encadeada"

    def __init__(self, cfg):
        super().__init__(cfg)
        self.util = cfg.tam_bloco - cfg.tam_ponteiro

    def _alocar(self, nome, tamanho):
        n = -(-tamanho // self.util)
        if n > self.disco.mapa_bits.livres:
            raise self._falta_espaco(n)
        ant, primeiro = None, None
        for _ in range(n):
            b = self.disco.mapa_bits.menor_livre()
            self.disco.reservar(b, nome, "D")           # conteudo[b] = None = fim da cadeia
            if ant is None:
                primeiro = b
            else:
                self.disco.conteudo[ant] = b            # ponteiro gravado no bloco anterior
            ant = b
        return Arquivo(nome, tamanho, n, inicio=primeiro)

    def _cadeia(self, arq):
        blocos, b = [], arq.inicio
        while b is not None:
            blocos.append(b)
            b = self.disco.conteudo[b]
        return blocos

    def _liberar(self, arq):
        blocos = self._cadeia(arq)
        for b in blocos:
            self.disco.liberar(b)
        return blocos

    def _localizar(self, arq, offset):
        k = offset // self.util                          # k-ésimo bloco, contando do zero
        b = arq.inicio
        for i in range(k + 1):                           # percorre a cadeia de verdade: k+1 leituras
            prox = self.disco.ler_bloco(b)
            if i < k:
                b = prox
        return b

    def blocos_arquivo(self, arq):
        return self._cadeia(arq), []

    def custo_disco(self, n_dados, n_ind):
        return n_dados * self.cfg.tam_ponteiro           # p bytes em cada bloco de dados
