"""Leitura do setup .txt: chave=valor, depois (opcional) '---' e comandos, um por linha."""
from dataclasses import dataclass

from core.erros import SimErro


class ConfigErro(SimErro):
    pass


@dataclass
class Config:
    metodo: str = "todos"
    blocos: int = 16
    tam_bloco: int = 512
    tam_ponteiro: int = 4
    politica: str = "first"
    compactacao: str = "nao"
    diretos: int = 12
    arquivos: int = 0
    tam_min: int = 1024
    tam_max: int = 131072
    distribuicao: str = "uniforme"
    prob_remocao: float = 0.4
    semente: int = 42

    @property
    def compacta(self):
        return self.compactacao == "sim"

    def validar(self):
        if self.metodo not in _ENUMS["metodo"] or self.politica not in _ENUMS["politica"] \
                or self.compactacao not in _ENUMS["compactacao"] or self.distribuicao not in _ENUMS["distribuicao"]:
            raise ConfigErro("valor inválido em metodo/politica/compactacao/distribuicao")
        if self.blocos <= 0 or self.tam_bloco <= 0 or self.tam_ponteiro <= 0:
            raise ConfigErro("blocos, tam_bloco e tam_ponteiro devem ser maiores que 0")
        if self.tam_ponteiro >= self.tam_bloco:
            raise ConfigErro("tam_ponteiro deve ser menor que tam_bloco")
        if self.diretos < 0 or self.arquivos < 0:
            raise ConfigErro("diretos e arquivos não podem ser negativos")
        if self.tam_min < 1 or self.tam_max < self.tam_min:
            raise ConfigErro("tam_min deve ser >= 1 e tam_max >= tam_min")
        if not 0 <= self.prob_remocao <= 1:
            raise ConfigErro("prob_remocao deve estar entre 0 e 1")


_ENUMS = {
    "metodo": {"contigua", "encadeada", "fat", "inode", "todos"},
    "politica": {"first", "best", "worst"},
    "compactacao": {"sim", "nao"},
    "distribuicao": {"uniforme", "pequenos"},
}
_INTS = {"blocos", "tam_bloco", "tam_ponteiro", "diretos", "arquivos", "tam_min", "tam_max", "semente"}


def ler_setup(caminho):
    """Devolve (Config, lista_de_comandos). Aceita CRLF/LF, linhas em branco, # e espaços ao redor do '='."""
    with open(caminho, "r", encoding="utf-8-sig", errors="replace") as f:
        linhas = f.read().splitlines()
    valores, comandos, em_comandos = {}, [], False
    for num, bruta in enumerate(linhas, 1):
        linha = bruta.strip()
        if not linha or linha.startswith("#"):
            continue
        if linha == "---":
            em_comandos = True
        elif em_comandos:
            comandos.append(linha)
        else:
            if "=" not in linha:
                raise ConfigErro(f"linha {num}: esperado chave=valor, achei '{linha}'")
            chave, valor = (s.strip() for s in linha.split("=", 1))
            chave = chave.lower()
            if chave not in Config.__dataclass_fields__:
                raise ConfigErro(f"linha {num}: parâmetro desconhecido '{chave}'")
            try:
                if chave in _INTS:
                    valores[chave] = int(valor)
                elif chave == "prob_remocao":
                    valores[chave] = float(valor.replace(",", "."))
                else:
                    valores[chave] = valor.lower()
            except ValueError:
                raise ConfigErro(f"linha {num}: valor inválido '{valor}' para '{chave}'")
    cfg = Config(**valores)
    cfg.validar()
    return cfg, comandos
