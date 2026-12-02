"""Alocação CONTÍGUA. Metadados: início + nº de blocos (nenhum ponteiro).
Política first/best/worst; empate -> menor endereço. Compactação opcional, SÓ quando a
criação falharia por fragmentação externa (nunca automática a cada criação)."""
from alocadores.base import Alocador, faixas
from core.arquivo import Arquivo
from core.erros import FalhaCriacao


class Contiguo(Alocador):
    nome = "contigua"

    def _escolher(self, n):
        """Início do trecho escolhido pela política, ou None se nenhum comporta n blocos."""
        escolhido = None
        for ini, comp in self.disco.mapa_bits.trechos_livres():   # ordem de endereço
            if comp < n:
                continue
            if self.cfg.politica == "first":
                return ini
            if escolhido is None:
                escolhido = (ini, comp)
            elif self.cfg.politica == "best" and comp < escolhido[1]:    # estrito: empate fica com o menor endereço
                escolhido = (ini, comp)
            elif self.cfg.politica == "worst" and comp > escolhido[1]:
                escolhido = (ini, comp)
        return None if escolhido is None else escolhido[0]

    def _alocar(self, nome, tamanho):
        n = -(-tamanho // self.cfg.tam_bloco)
        mb = self.disco.mapa_bits
        if n > mb.livres:
            raise self._falta_espaco(n)
        ini = self._escolher(n)
        if ini is None:                                   # há blocos livres, mas nenhum buraco serve
            if not self.cfg.compacta:
                maior = max(c for _, c in mb.trechos_livres())
                raise FalhaCriacao("fragmentacao", f"fragmentação externa: há {mb.livres} blocos livres "
                                   f"(precisa de {n}), mas o maior buraco tem {maior}")
            movidos = self._compactar()
            self.blocos_movidos += movidos
            self.aviso = f"compactação executada: {movidos} blocos movidos"
            ini = self._escolher(n)
        for i in range(ini, ini + n):
            self.disco.reservar(i, nome, "D")
        return Arquivo(nome, tamanho, n, inicio=ini)

    def _compactar(self):
        """Leva cada arquivo, por endereço, para logo depois do anterior, mantendo a ordem."""
        arqs = sorted(self.diretorio.todos(), key=lambda a: a.inicio)
        cursor, plano = 0, []
        for a in arqs:
            if a.inicio != cursor:
                plano.append((a, cursor))
            cursor += a.n_dados
        for a, _ in plano:
            for i in range(a.inicio, a.inicio + a.n_dados):
                self.disco.liberar(i)
        movidos = 0
        for a, novo in plano:
            for i in range(novo, novo + a.n_dados):
                self.disco.reservar(i, a.nome, "D")
            a.inicio = novo
            movidos += a.n_dados            # arquivo que muda de posição: todos os blocos contam
        return movidos

    def _liberar(self, arq):
        blocos = list(range(arq.inicio, arq.inicio + arq.n_dados))
        for b in blocos:
            self.disco.liberar(b)
        return blocos

    def _localizar(self, arq, offset):
        bloco = arq.inicio + offset // self.cfg.tam_bloco
        self.disco.ler_bloco(bloco)                     # 1 leitura
        return bloco

    def blocos_arquivo(self, arq):
        return list(range(arq.inicio, arq.inicio + arq.n_dados)), []

    def descricao(self, arq):
        return faixas(self.blocos_arquivo(arq)[0])
