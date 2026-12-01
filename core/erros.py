"""Exceções do simulador. SimErro = erro de comando (não encerra o programa)."""


class SimErro(Exception):
    pass


class FalhaCriacao(SimErro):
    """Criação que não coube. motivo: 'espaco', 'fragmentacao' ou 'limite'."""

    def __init__(self, motivo, mensagem):
        super().__init__(mensagem)
        self.motivo = motivo
