"""Controle de blocos livres: MAPA DE BITS (1 = ocupado, 0 = livre).
Usado pelos quatro mecanismos. Fica na memória (não ocupa blocos do disco simulado)."""
import re


class MapaDeBits:
    def __init__(self, n):
        self.n = n
        self.bits = bytearray(n)
        self.livres = n

    @property
    def ocupados(self):
        return self.n - self.livres

    def ocupado(self, i):
        return self.bits[i] == 1

    def ocupar(self, i):
        if self.bits[i]:
            raise RuntimeError(f"bloco {i} já está ocupado (alocação dupla)")
        self.bits[i] = 1
        self.livres -= 1

    def liberar(self, i):
        if not self.bits[i]:
            raise RuntimeError(f"bloco {i} já está livre")
        self.bits[i] = 0
        self.livres += 1

    def menor_livre(self):
        """Regra comum: sempre o livre de menor número."""
        i = self.bits.find(0)
        return None if i < 0 else i

    def trechos_livres(self):
        """Lista de (inicio, comprimento) dos buracos, em ordem de endereço."""
        return [(m.start(), m.end() - m.start()) for m in re.finditer(rb"\x00+", self.bits)]
