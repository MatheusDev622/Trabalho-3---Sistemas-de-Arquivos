"""Diretório único: nome -> Arquivo (ordem de criação preservada)."""
from core.erros import SimErro


class Diretorio:
    def __init__(self):
        self._arqs = {}

    def __contains__(self, nome):
        return nome in self._arqs

    def __len__(self):
        return len(self._arqs)

    def adicionar(self, arq):
        self._arqs[arq.nome] = arq

    def obter(self, nome):
        if nome not in self._arqs:
            raise SimErro(f"arquivo '{nome}' não existe")
        return self._arqs[nome]

    def remover(self, nome):
        del self._arqs[nome]

    def todos(self):
        return list(self._arqs.values())
