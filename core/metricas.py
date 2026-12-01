"""Métricas calculadas a partir do ESTADO REAL do alocador (nada inventado)."""
import random


def contar_trechos(blocos):
    b = sorted(blocos)
    return 0 if not b else 1 + sum(1 for x, y in zip(b, b[1:]) if y != x + 1)


def calcular(aloc, semente=0, amostras=3):
    d, mb = aloc.disco, aloc.disco.mapa_bits
    arqs = aloc.diretorio.todos()
    n_dados = n_ind = frag = 0
    esp = []
    for a in arqs:
        bd, bi = aloc.blocos_arquivo(a)
        n_dados += len(bd)
        n_ind += len(bi)
        frag += len(bd) * aloc.util - a.tamanho
        esp.append(contar_trechos(bd + bi))
    # leituras por acesso aleatório: offsets sorteados (semente fixa) em cada arquivo
    rng, leit, salvo = random.Random(semente), [], d.leituras
    for a in arqs:
        for _ in range(amostras):
            leit.append(aloc.ler(a.nome, rng.randrange(a.tamanho))[1])
    d.leituras = salvo
    trechos = mb.trechos_livres()
    ev = aloc.eventos_falha
    primeira = next((o for _, o, m in ev if m == "fragmentacao"), None)
    return {
        "n_blocos": d.n, "arquivos": len(arqs),
        "ocupados": mb.ocupados, "livres": mb.livres, "dados": n_dados, "indiretos": n_ind,
        "ocupacao": mb.ocupados / d.n,
        "tentativas": aloc.tentativas, "criados": aloc.criados,
        "falhas_espaco": aloc.falhas["espaco"], "falhas_frag": aloc.falhas["fragmentacao"],
        "falhas_limite": aloc.falhas["limite"],
        "buracos": len(trechos), "maior_buraco": max((c for _, c in trechos), default=0),
        "frag_interna": frag,
        "disco_loc": aloc.custo_disco(n_dados, n_ind),
        "memoria": aloc.custo_memoria(),
        "esp_medio": sum(esp) / len(esp) if esp else 0.0, "esp_max": max(esp, default=0),
        "leit_medio": sum(leit) / len(leit) if leit else 0.0, "leit_max": max(leit, default=0),
        "blocos_movidos": aloc.blocos_movidos,
        "ocup_primeira_frag": primeira,
    }


_LINHAS = [
    ("Ocupação do disco", lambda m: f"{m['ocupacao']*100:.1f}% ({m['ocupados']}/{m['n_blocos']})"),
    ("Blocos de dados / indiretos", lambda m: f"{m['dados']} / {m['indiretos']}"),
    ("Arquivos existentes", lambda m: str(m["arquivos"])),
    ("Tentativas / criados", lambda m: f"{m['tentativas']} / {m['criados']}"),
    ("Falhas: falta de espaço", lambda m: str(m["falhas_espaco"])),
    ("Falhas: fragmentação externa", lambda m: str(m["falhas_frag"])),
    ("Falhas: limite de endereçamento", lambda m: str(m["falhas_limite"])),
    ("Buracos / maior (blocos)", lambda m: f"{m['buracos']} / {m['maior_buraco']}"),
    ("Frag. interna (bytes)", lambda m: str(m["frag_interna"])),
    ("Disco p/ localizar (bytes)", lambda m: str(m["disco_loc"])),
    ("Memória p/ localizar (bytes)", lambda m: str(m["memoria"])),
    ("Espalhamento méd / máx (trechos)", lambda m: f"{m['esp_medio']:.2f} / {m['esp_max']}"),
    ("Leituras por acesso méd / máx", lambda m: f"{m['leit_medio']:.2f} / {m['leit_max']}"),
    ("Blocos movidos (compactação)", lambda m: str(m["blocos_movidos"])),
]


def tabela(por_mecanismo):
    """por_mecanismo: dict nome -> dict de métricas. Devolve tabela de texto."""
    nomes = list(por_mecanismo)
    cel = [[r[0]] + [r[1](por_mecanismo[n]) for n in nomes] for r in _LINHAS]
    cab = ["Métrica"] + nomes
    larg = [max(len(x[i]) for x in cel + [cab]) for i in range(len(cab))]
    fmt = lambda l: "  ".join(c.ljust(larg[i]) for i, c in enumerate(l))
    return "\n".join([fmt(cab), "  ".join("-" * w for w in larg)] + [fmt(l) for l in cel])
