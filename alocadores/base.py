"""Interface comum dos quatro mecanismos: criar, remover, ler (+ blocos_arquivo, custos)."""
from core.arquivo import Arquivo
from core.diretorio import Diretorio
from core.disco import Disco
from core.erros import FalhaCriacao, SimErro


def faixas(blocos):
    """[3,4,5,6,9] -> '3-6, 9'"""
    if not blocos:
        return "-"
    b = sorted(blocos)
    partes, ini, ant = [], b[0], b[0]
    for x in b[1:] + [None]:
        if x is not None and x == ant + 1:
            ant = x
            continue
        partes.append(f"{ini}-{ant}" if ant > ini else str(ini))
        ini = ant = x
    return ", ".join(partes)


class Alocador:
    nome = "base"

    def __init__(self, cfg):
        self.cfg = cfg
        self.disco = Disco(cfg.blocos, cfg.tam_bloco)   # blocos do disco
        self.diretorio = Diretorio()                    # metadados (memória)
        self.util = cfg.tam_bloco                       # bytes úteis de dados por bloco
        self.tentativas = self.criados = self.blocos_movidos = 0
        self.falhas = {"espaco": 0, "fragmentacao": 0, "limite": 0}
        self.eventos_falha = []                         # (tentativa, ocupação, motivo)
        self.aviso = None

    # ---- operações públicas ----
    def ocupacao(self):
        return self.disco.mapa_bits.ocupados / self.disco.n

    def criar(self, nome, tamanho):
        if nome in self.diretorio:
            raise SimErro(f"arquivo '{nome}' já existe")
        if tamanho <= 0:
            raise SimErro("tamanho inválido (deve ser inteiro maior que 0)")
        self.tentativas += 1
        self.aviso = None
        try:
            arq = self._alocar(nome, tamanho)       # atômico: ou aloca tudo ou nada
        except FalhaCriacao as f:
            self.falhas[f.motivo] += 1
            self.eventos_falha.append((self.tentativas, self.ocupacao(), f.motivo))
            raise
        self.diretorio.adicionar(arq)
        self.criados += 1
        return arq

    def remover(self, nome):
        arq = self.diretorio.obter(nome)
        liberados = self._liberar(arq)
        self.diretorio.remover(nome)
        return liberados

    def ler(self, nome, offset):
        """Devolve (bloco que contém o byte, nº de leituras de disco)."""
        arq = self.diretorio.obter(nome)
        if offset < 0 or offset >= arq.tamanho:
            raise SimErro(f"offset {offset} inválido (arquivo '{nome}' tem {arq.tamanho} bytes)")
        antes = self.disco.leituras
        bloco = self._localizar(arq, offset)
        return bloco, self.disco.leituras - antes

    # ---- ganchos de cada mecanismo ----
    def _alocar(self, nome, tamanho): raise NotImplementedError
    def _liberar(self, arq): raise NotImplementedError
    def _localizar(self, arq, offset): raise NotImplementedError
    def blocos_arquivo(self, arq): raise NotImplementedError   # (dados, indiretos), sem contar leituras
    def descricao(self, arq): return ", ".join(map(str, self.blocos_arquivo(arq)[0]))
    def custo_disco(self, n_dados, n_ind): return 0
    def custo_memoria(self): return 0

    def _falta_espaco(self, n_precisa, extra=""):
        livres = self.disco.mapa_bits.livres
        return FalhaCriacao("espaco", f"falta de espaço: precisa de {n_precisa} blocos{extra}, há {livres} livres")

    def verificar(self):
        """Consistência: diretório x bitmap x donos dos blocos x mapa. Levanta AssertionError."""
        d, vistos = self.disco, {}
        for a in self.diretorio.todos():
            bd, bi = self.blocos_arquivo(a)
            assert len(bd) == a.n_dados, f"{a.nome}: nº de blocos de dados"
            for b in bd + bi:
                assert b not in vistos, f"bloco {b} em dois arquivos"
                vistos[b] = a.nome
                assert d.mapa_bits.ocupado(b) and d.dono[b] == a.nome
            assert all(d.tipo[b] == "D" for b in bd) and all(d.tipo[b] == "I" for b in bi)
        assert len(vistos) == d.mapa_bits.ocupados == d.n - d.mapa_bits.livres
        assert all(d.dono[i] is None for i in range(d.n) if i not in vistos)
        assert len(d.mapa()) == d.n
