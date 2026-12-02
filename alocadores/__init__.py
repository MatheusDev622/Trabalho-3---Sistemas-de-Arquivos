from alocadores.contiguo import Contiguo
from alocadores.encadeado import Encadeado
from alocadores.fat import FAT
from alocadores.inode import INode

MECANISMOS = {"contigua": Contiguo, "encadeada": Encadeado, "fat": FAT, "inode": INode}
