import unittest

from alocadores import MECANISMOS
from core.erros import FalhaCriacao, SimErro
from simulacao.carga_automatica import executar_carga, gerar_passos
from simulacao.executor import criar_alocadores, executar_comando
from core import metricas
from utils.configuracao import Config, ConfigErro, ler_setup
import os, tempfile


def cfg(**kw):
    base = dict(metodo="todos", blocos=16, tam_bloco=512, tam_ponteiro=4, diretos=4)
    base.update(kw)
    c = Config(**base)
    c.validar()
    return c


def exemplo(nome, **kw):
    a = MECANISMOS[nome](cfg(**kw))
    a.criar("A", 1500); a.criar("B", 2048); a.criar("C", 1000); a.remover("B"); a.criar("D", 3000)
    erro = None
    try:
        a.criar("E", 2500)
    except FalhaCriacao as f:
        erro = f
    return a, erro


class TestExemploDoEnunciado(unittest.TestCase):
    def test_contigua(self):
        a, e = exemplo("contigua")
        self.assertEqual(a.disco.mapa(), "AAA....CCDDDDDD.")
        self.assertEqual(e.motivo, "fragmentacao")
        self.assertEqual(a.ler("D", 2600), (14, 1))
        self.assertEqual(a.diretorio.obter("D").inicio, 9)
        a.verificar()

    def test_contigua_com_compactacao(self):
        a, e = exemplo("contigua", compactacao="sim")
        self.assertIsNone(e)
        self.assertEqual(a.disco.mapa(), "AAACCDDDDDDEEEEE")
        self.assertEqual(a.blocos_movidos, 8)
        self.assertEqual(a.ler("D", 2600), (10, 1))
        a.verificar()

    def test_encadeada(self):
        a, e = exemplo("encadeada")
        self.assertIsNone(e)
        self.assertEqual(a.disco.mapa(), "AAADDDDDCCDEEEEE")
        self.assertEqual(a.blocos_arquivo(a.diretorio.obter("D"))[0], [3, 4, 5, 6, 7, 10])
        self.assertEqual(a.ler("D", 2600), (10, 6))
        a.verificar()

    def test_fat(self):
        a, e = exemplo("fat")
        self.assertIsNone(e)
        self.assertEqual(a.disco.mapa(), "AAADDDDCCDDEEEEE")
        self.assertEqual(a.ler("D", 2600), (10, 1))
        self.assertEqual(a.custo_memoria(), 64)
        a.verificar()

    def test_inode(self):
        a, e = exemplo("inode")
        self.assertEqual(e.motivo, "espaco")
        self.assertEqual(a.disco.mapa(), "AAADDDDCCdDD....")
        ino = a.diretorio.obter("D").inode
        self.assertEqual((ino.diretos, ino.simples, a.disco.conteudo[9]), ([3, 4, 5, 6], 9, [10, 11]))
        self.assertEqual(a.ler("D", 2600), (11, 2))
        a.verificar()


class TestContigua(unittest.TestCase):
    def _disco_com_buracos(self, politica, remover):
        a = MECANISMOS["contigua"](cfg(blocos=20, politica=politica))
        for i in range(20):
            a.criar(f"f{i:02d}", 512)
        for i in remover:
            a.remover(f"f{i:02d}")
        return a

    def test_first_best_worst(self):
        rem = [2, 3, 4, 5, 6, 9, 10, 11, 14, 15, 16, 17, 18, 19]   # buracos 5, 3, 6
        for pol, esperado in (("first", 2), ("best", 9), ("worst", 14)):
            a = self._disco_com_buracos(pol, rem)
            self.assertEqual(a.criar("Z", 1536).inicio, esperado, pol)
            a.verificar()

    def test_empate_menor_endereco(self):
        rem = [1, 2, 3, 4, 6, 7, 8, 9]                              # dois buracos de 4
        for pol in ("best", "worst"):
            self.assertEqual(self._disco_com_buracos(pol, rem).criar("Z", 1536).inicio, 1)

    def test_compactacao_so_quando_ha_fragmentacao(self):
        a, _ = exemplo("contigua", compactacao="sim", blocos=32)     # E cabe: nada de compactar
        self.assertEqual(a.blocos_movidos, 0)
        a = MECANISMOS["contigua"](cfg(compactacao="sim"))
        a.criar("A", 512 * 16)
        with self.assertRaises(FalhaCriacao) as c:                   # disco cheio: falta de espaço, não compacta
            a.criar("B", 512)
        self.assertEqual((c.exception.motivo, a.blocos_movidos), ("espaco", 0))

    def test_sem_compactacao_mapa_fragmentado(self):
        a, _ = exemplo("contigua", compactacao="nao")
        self.assertIn(".", a.disco.mapa()[:7]); self.assertEqual(a.blocos_movidos, 0)


class TestComum(unittest.TestCase):
    def todos(self, **kw):
        return {n: C(cfg(**kw)) for n, C in MECANISMOS.items()}

    def test_erros_de_comando(self):
        for n, a in self.todos().items():
            a.criar("A", 100)
            with self.assertRaises(SimErro): a.criar("A", 100)       # duplicado
            with self.assertRaises(SimErro): a.criar("X", 0)         # tamanho inválido
            with self.assertRaises(SimErro): a.remover("Z")
            with self.assertRaises(SimErro): a.ler("Z", 0)
            with self.assertRaises(SimErro): a.ler("A", 100)         # offset além do fim
            with self.assertRaises(SimErro): a.ler("A", -1)
            self.assertEqual(a.ler("A", 99)[1] >= 1, True)

    def test_disco_cheio_e_atomicidade(self):
        for n, a in self.todos().items():
            a.criar("A", 512 * 8 - 100)
            antes = (a.disco.mapa(), a.disco.mapa_bits.livres, len(a.diretorio))
            with self.assertRaises(FalhaCriacao): a.criar("B", 512 * 100)
            self.assertEqual(antes, (a.disco.mapa(), a.disco.mapa_bits.livres, len(a.diretorio)), n)
            self.assertNotIn("B", a.diretorio); a.verificar()

    def test_liberacao_e_reutilizacao(self):
        for n, a in self.todos(blocos=64).items():
            for i in range(10): a.criar(f"a{i}", 1000 + 300 * i)
            mapa1 = None
            a.criar("X", 2000); mapa1 = a.disco.mapa()
            a.remover("X"); a.verificar()
            a.criar("Y", 2000)                                       # reaproveita os mesmos blocos livres
            self.assertEqual(a.disco.mapa().replace("Y", "X"), mapa1, n)
            for i in range(10): a.remover(f"a{i}")
            a.remover("Y")
            self.assertEqual(a.disco.mapa_bits.livres, 64, n)
            self.assertEqual(a.disco.mapa(), "." * 64)

    def test_leituras_em_posicoes_diferentes(self):
        fat, enc = self.todos(blocos=64)["fat"], self.todos(blocos=64)["encadeada"]
        for a, util in ((fat, 512), (enc, 508)):
            a.criar("F", 10 * util)
            for k in range(10):
                bloco, n = a.ler("F", k * util)
                self.assertEqual(bloco, a.blocos_arquivo(a.diretorio.obter("F"))[0][k])
                self.assertEqual(n, 1 if a is fat else k + 1)

    def test_memoria_fat_e_inode(self):
        t = self.todos(blocos=100, diretos=12)
        t["inode"].criar("a", 100); t["inode"].criar("b", 100)
        self.assertEqual(t["fat"].custo_memoria(), 100 * 4)
        self.assertEqual(t["inode"].custo_memoria(), 2 * 4 * (12 + 3))


class TestINodes(unittest.TestCase):
    def setUp(self):
        self.a = MECANISMOS["inode"](cfg(blocos=200, tam_bloco=64, tam_ponteiro=4, diretos=2))  # B/p = 16

    def test_somente_diretos(self):
        arq = self.a.criar("a", 64 * 2)
        self.assertEqual(self.a.blocos_arquivo(arq)[1], [])
        self.assertEqual(self.a.ler("a", 70)[1], 1)

    def test_indireto_simples(self):
        arq = self.a.criar("a", 64 * 10)                             # 2 diretos + 8 no simples
        self.assertEqual(len(self.a.blocos_arquivo(arq)[1]), 1)
        self.assertEqual(self.a.disco.mapa()[:3], "AAa")             # indireto antes do 1º dado que o usa
        self.assertEqual(self.a.ler("a", 64 * 5)[1], 2)

    def test_indireto_duplo(self):
        arq = self.a.criar("a", 64 * 23)                             # 2 + 16 + 5
        dados, ind = self.a.blocos_arquivo(arq)
        self.assertEqual((len(dados), len(ind)), (23, 3))
        self.assertEqual(self.a.disco.mapa_bits.ocupados, 26)
        self.assertEqual(self.a.disco.mapa()[2 + 1 + 16:2 + 1 + 16 + 3], "aaA")   # duplo, simples, dado
        for j in (0, 1, 2, 17, 18, 19, 22):
            bloco, n = self.a.ler("a", j * 64)
            self.assertEqual(bloco, dados[j])
            self.assertEqual(n, 1 if j < 2 else 2 if j < 18 else 3, j)
        self.assertEqual(self.a.custo_disco(23, 3), 3 * 64)
        self.a.verificar(); self.a.remover("a")
        self.assertEqual(self.a.disco.mapa_bits.livres, 200)

    def test_limite_de_enderecamento(self):
        with self.assertRaises(FalhaCriacao) as c:
            self.a.criar("a", 64 * (2 + 16 + 256 + 1))
        self.assertEqual(c.exception.motivo, "limite")
        self.assertEqual(self.a.disco.mapa_bits.livres, 200)


class TestCargaEConfig(unittest.TestCase):
    def cfg_carga(self, **kw):
        base = dict(blocos=1024, tam_min=1024, tam_max=16384, arquivos=300, prob_remocao=0.4, semente=7)
        base.update(kw)
        return cfg(**base)

    def rodar(self, c):
        passos, res = gerar_passos(c), {}
        for n, a in criar_alocadores(c).items():
            executar_carga(a, passos, c.prob_remocao)
            a.verificar()
            res[n] = metricas.calcular(a, c.semente)
        return res

    def test_reprodutibilidade_e_mesmo_workload(self):
        c = self.cfg_carga()
        self.assertEqual(gerar_passos(c), gerar_passos(c))
        self.assertNotEqual(gerar_passos(c), gerar_passos(self.cfg_carga(semente=8)))
        self.assertEqual(self.rodar(c), self.rodar(c))
        for r in self.rodar(c).values(): self.assertEqual(r["tentativas"], 300)

    def test_comparacao_entre_mecanismos(self):
        r = self.rodar(self.cfg_carga(blocos=2048, tam_max=32768))
        self.assertEqual((r["encadeada"]["falhas_frag"], r["fat"]["falhas_frag"], r["inode"]["falhas_frag"]), (0, 0, 0))
        self.assertEqual(r["fat"]["memoria"], 2048 * 4)
        self.assertEqual(r["contigua"]["memoria"], 0)
        self.assertEqual(r["fat"]["leit_max"], 1)
        self.assertGreater(r["encadeada"]["leit_medio"], r["inode"]["leit_medio"])
        self.assertGreater(r["encadeada"]["disco_loc"], 0)
        self.assertEqual(r["contigua"]["esp_max"], 1)

    def test_compactacao_elimina_falhas_de_fragmentacao(self):
        sem = self.rodar(self.cfg_carga(compactacao="nao", prob_remocao=0.5))["contigua"]
        com = self.rodar(self.cfg_carga(compactacao="sim", prob_remocao=0.5))["contigua"]
        self.assertGreater(sem["falhas_frag"], 0)
        self.assertEqual(com["falhas_frag"], 0)
        self.assertGreater(com["blocos_movidos"], 0)

    def test_distribuicao_pequenos(self):
        u = gerar_passos(self.cfg_carga(distribuicao="uniforme", arquivos=500))
        p = gerar_passos(self.cfg_carga(distribuicao="pequenos", arquivos=500))
        self.assertLess(sum(x.tamanho for x in p), sum(x.tamanho for x in u))

    def test_leitor_de_setup(self):
        txt = "\ufeff# comentario\r\n\r\n  metodo = fat \r\nblocos=32\r\ntam_bloco =  1024\r\n---\r\n# c\r\ncriar A 10\r\nmapa\r\n"
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8", newline="") as f:
            f.write(txt)
        c, cmds = ler_setup(f.name)
        self.assertEqual((c.metodo, c.blocos, c.tam_bloco, c.tam_ponteiro), ("fat", 32, 1024, 4))
        self.assertEqual(cmds, ["criar A 10", "mapa"])
        for ruim in ("blocos=abc", "xpto=1", "politica=medio", "sem igual"):
            with open(f.name, "w") as g: g.write(ruim)
            with self.assertRaises(ConfigErro): ler_setup(f.name)
        os.unlink(f.name)

    def test_executor_nao_encerra_em_erro(self):
        saida = []
        al = criar_alocadores(cfg(metodo="fat"))
        for l in ("criar A 100", "criar A 100", "remover Z", "ler Z 0", "ler A 999", "criar B -3", "criar B x",
                  "xpto", "criar", "mapa", "estat"):
            executar_comando(al, l, saida.append)
        self.assertEqual(sum(1 for s in saida if s.startswith("ERRO")), 8)
        self.assertIn("A", saida[-2])


if __name__ == "__main__":
    unittest.main()
