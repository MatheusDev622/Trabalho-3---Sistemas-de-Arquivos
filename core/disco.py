"""Disco simulado de tamanho FIXO: N blocos de B bytes.
Não guardamos bytes de dados, só quem é dono de cada bloco, o tipo e o conteúdo de controle:
  dono[i]     nome do arquivo (ou None se livre)
  tipo[i]     'D' dado, 'I' indireto de i-node
  conteudo[i] ponteiro 'próximo' (encadeada) ou lista de endereços (bloco indireto)
Todo acesso de leitura passa por ler_bloco(), que incrementa o contador de leituras."""
from core.blocos_livres import MapaDeBits


class Disco:
    def __init__(self, n_blocos, tam_bloco):
        self.n = n_blocos
        self.tam_bloco = tam_bloco
        self.mapa_bits = MapaDeBits(n_blocos)
        self.dono = [None] * n_blocos
        self.tipo = [None] * n_blocos
        self.conteudo = [None] * n_blocos
        self.leituras = 0

    def reservar(self, i, dono, tipo="D"):
        self.mapa_bits.ocupar(i)
        self.dono[i], self.tipo[i], self.conteudo[i] = dono, tipo, None

    def liberar(self, i):
        self.mapa_bits.liberar(i)
        self.dono[i] = self.tipo[i] = self.conteudo[i] = None

    def ler_bloco(self, i):
        """Uma leitura de disco. Devolve o conteúdo de controle do bloco."""
        self.leituras += 1
        return self.conteudo[i]

    def mapa(self):
        """Uma linha, um caractere por bloco: MAIÚSCULA=dado, minúscula=indireto, '.'=livre."""
        saida = []
        for i in range(self.n):
            if self.dono[i] is None:
                saida.append(".")
            elif self.tipo[i] == "D":
                saida.append(self.dono[i][0].upper())
            else:
                saida.append(self.dono[i][0].lower())
        return "".join(saida)
