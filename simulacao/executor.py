"""Interpreta os comandos manuais (criar, remover, ler, mapa, estat) em um ou vários alocadores."""
from alocadores import MECANISMOS
from alocadores.base import faixas
from core import metricas
from core.erros import FalhaCriacao, SimErro


def criar_alocadores(cfg):
    nomes = list(MECANISMOS) if cfg.metodo == "todos" else [cfg.metodo]
    return {n: MECANISMOS[n](cfg) for n in nomes}      # metodo=todos: um disco independente por mecanismo


def _inteiro(texto, o_que):
    try:
        return int(texto)
    except ValueError:
        raise SimErro(f"{o_que} inválido '{texto}' (use inteiro)")


def _interpretar(cmd, args):
    """Valida a sintaxe e devolve uma função(alocador) -> texto."""
    def exige(n, uso):
        if len(args) != n:
            raise SimErro(f"uso: {uso}")

    if cmd == "criar":
        exige(2, "criar <nome> <tamanho>")
        nome, tam = args[0], _inteiro(args[1], "tamanho")
        if tam <= 0:
            raise SimErro("tamanho inválido (deve ser maior que 0)")

        def f(a):
            arq = a.criar(nome, tam)
            bd, bi = a.blocos_arquivo(arq)
            extra = f" + {len(bi)} indireto(s)" if bi else ""
            aviso = f" [{a.aviso}]" if a.aviso else ""
            return f"criado '{nome}' ({tam} bytes): {len(bd)} bloco(s) de dados{extra} -> {a.descricao(arq)}{aviso}"
        return f
    if cmd == "remover":
        exige(1, "remover <nome>")
        return lambda a: f"removido '{args[0]}': blocos liberados {faixas(a.remover(args[0]))}"
    if cmd == "ler":
        exige(2, "ler <nome> <offset>")
        nome, off = args[0], _inteiro(args[1], "offset")

        def f(a):
            bloco, n = a.ler(nome, off)
            return f"'{nome}' offset {off}: bloco {bloco}, {n} leitura(s) de disco"
        return f
    if cmd == "mapa":
        exige(0, "mapa")
        return lambda a: a.disco.mapa()
    raise SimErro(f"comando desconhecido '{cmd}' (use criar, remover, ler, mapa, estat)")


def executar_comando(alocs, linha, saida=print):
    partes = linha.split()
    cmd, args = partes[0].lower(), partes[1:]
    try:
        if cmd == "estat":
            if args:
                raise SimErro("uso: estat")
            saida(metricas.tabela({n: metricas.calcular(a) for n, a in alocs.items()}))
            return
        op = _interpretar(cmd, args)
    except SimErro as e:
        saida(f"ERRO: {e}")
        return
    for nome, a in alocs.items():
        try:
            texto = op(a)
        except FalhaCriacao as e:
            texto = f"FALHA: {e}"
        except SimErro as e:
            texto = f"ERRO: {e}"
        saida(texto if len(alocs) == 1 else f"[{nome:<9}] {texto}")
