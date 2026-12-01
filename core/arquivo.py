"""Metadados de um arquivo. Ficam no DIRETÓRIO (memória), não nos blocos do disco."""
from dataclasses import dataclass, field


@dataclass
class Inode:
    diretos: list = field(default_factory=list)   # endereços diretos (até D)
    simples: int = None                           # nº do bloco indireto simples
    duplo: int = None                             # nº do bloco indireto duplo


@dataclass
class Arquivo:
    nome: str
    tamanho: int            # bytes
    n_dados: int            # quantidade de blocos de dados
    inicio: int = None      # contígua: 1º bloco; encadeada/FAT: 1º bloco da cadeia
    inode: Inode = None     # só no mecanismo i-node
