# Simulador de alocação de arquivos (Trabalho 3 - Sistemas Operacionais, IFCE Maracanaú)

Contígua (first/best/worst + compactação opcional), lista encadeada, FAT e i-nodes, comparados sob a mesma carga.
Python 3.8+, **só biblioteca padrão** (matplotlib é opcional, só para gráficos).

## Como rodar (Windows / VS Code, terminal na pasta do projeto)
```
python main.py config.txt                       # caso do enunciado (seção 5), 4 mecanismos
python main.py setups/exemplo_compactacao.txt   # mesmo caso com compactacao=sim
python main.py setups/carga.txt                 # carga automática (1000 tentativas)
python main.py config.txt -i                    # depois do setup, aceita comandos digitados
python -m unittest discover -v                  # 24 testes automáticos
python -m simulacao.experimentos --suite tudo --sementes 10 --saida resultados
python -m simulacao.graficos resultados/ocupacao.csv arquivos ocupacao_media mecanismo   # opcional
```
Sem argumento, `main.py` lê `config.txt`. Comandos: `criar <nome> <tamanho>`, `remover <nome>`, `ler <nome> <offset>`, `mapa`, `estat`.

## Estrutura
| Arquivo | Responsabilidade |
|---|---|
| `main.py` | lê o setup, executa comandos e depois a carga automática (em discos novos) |
| `utils/configuracao.py` | `Config` (padrões + validação) e `ler_setup` (comentários, CRLF, `---`) |
| `core/disco.py` | disco FIXO de N blocos: dono, tipo (D/I), conteúdo de controle, contador de leituras, `mapa()` |
| `core/blocos_livres.py` | mapa de bits comum aos 4 mecanismos (menor livre, buracos) |
| `core/arquivo.py`, `core/diretorio.py` | metadados (na memória) e diretório nome -> arquivo |
| `core/metricas.py` | todas as métricas a partir do estado real + tabela de `estat` |
| `alocadores/base.py` | interface comum: `criar` (atômico), `remover`, `ler`, `verificar` |
| `alocadores/contiguo.py` `encadeado.py` `fat.py` `inode.py` | um mecanismo por arquivo |
| `simulacao/executor.py` | interpreta comandos e trata erros sem encerrar |
| `simulacao/carga_automatica.py` | passos pré-gerados por semente, iguais para os 4 mecanismos |
| `simulacao/experimentos.py`, `graficos.py` | varreduras de parâmetros, média/desvio em CSV e Markdown |
| `tests/test_simulador.py` | testes (inclui o caso do PDF nos 4 mecanismos) |

## Onde ficam os metadados
- **Memória (fora dos blocos):** diretório (nome, tamanho, 1º bloco / início, nº de blocos, i-node), mapa de bits, tabela FAT, i-nodes.
- **Dentro dos blocos do disco simulado:** ponteiro "próximo" da encadeada (p bytes de cada bloco) e blocos indiretos dos i-nodes (minúscula no mapa).

## Decisões
- nº de blocos = teto(tamanho / bytes úteis) (os slides escrevem ⌊⌋, mas o resultado do PDF exige teto: B=2048 -> 5 blocos na encadeada).
- Compactação: só com `compactacao=sim` **e** quando a criação falharia por fragmentação externa (nunca a cada criação).
- Falha de i-node por exceder D + B/p + (B/p)^2 blocos é contada à parte ("limite de endereçamento").
- Espalhamento = nº de trechos contíguos entre TODOS os blocos do arquivo (dados + indiretos).
- Leituras por acesso: 3 offsets sorteados (semente do setup) por arquivo existente; média e máximo.
- Memória dos i-nodes = arquivos x 4 x (D+3); FAT = N x p; o diretório não é contabilizado (conforme o enunciado).

## Declaração de uso de IA
Ferramentas de IA (Claude, da Anthropic) foram usadas como apoio no desenvolvimento e na estruturação do código. A equipe revisou o material e responde por cada decisão e por cada linha do código.
