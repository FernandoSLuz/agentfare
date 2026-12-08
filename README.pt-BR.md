[English](README.md) | **Português (Brasil)**

<p align="center">
  <img src="docs/images/hero.png" alt="Banner do AgentFare: saiba quanto seus agentes de código com IA custam e mande o trabalho de rotina para modelos mais baratos. Um cartão compara US$ 193,96 gastos em sessões inventadas com US$ 152,42 com o roteador, ou 21,4% a menos." width="100%">
</p>

# AgentFare

Saiba quanto seus agentes de código com IA custam e onde um modelo mais barato teria dado conta do trabalho.

[![CI](https://github.com/FernandoSLuz/agentfare/actions/workflows/ci.yml/badge.svg)](https://github.com/FernandoSLuz/agentfare/actions/workflows/ci.yml)
[![Licença: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.11 ou mais novo](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)
[![Plataformas: Linux e macOS](https://img.shields.io/badge/platforms-Linux%20%7C%20macOS-lightgrey.svg)](docs/GETTING-STARTED.pt-BR.md#requisitos-e-onde-o-agentfare-lê)
[![Local primeiro, sem telemetria](https://img.shields.io/badge/local--first-no%20telemetry-brightgreen.svg)](docs/HOW-IT-WORKS.pt-BR.md#privacidade)
[![Me pague um café](https://img.shields.io/badge/buy%20me%20a%20coffee-fernandosluz-FFDD00.svg?logo=buymeacoffee&logoColor=black)](https://www.buymeacoffee.com/fernandosluz)

[Início rápido](#início-rápido) | [Capturas de tela](docs/SCREENSHOTS.pt-BR.md) | [Configuração](docs/CONFIGURATION.pt-BR.md#configuração-em-60-segundos) | [Limitações](#limitações) | [FAQ](#perguntas-frequentes-e-solução-de-problemas) | [Documentação](#documentação)

O AgentFare lê os logs de sessão que o Claude Code, o Codex CLI e o Gemini CLI já gravam na sua máquina e calcula o preço de cada sessão a partir da contagem de tokens. Ele mostra onde um modelo mais barato provavelmente teria dado conta do trabalho e pode escolher um modelo para a sua próxima tarefa antes de você começá-la. As sessões ficam em um arquivo SQLite local, os preços em uma tabela YAML que você pode editar, e nada sai da sua máquina, exceto o `agentfare prices --refresh`, que é opcional.

Os preços dos tokens variam muito entre modelos. Na tabela de preços deste repositório, o `gpt-6-astra` custa US$ 10,00 por milhão de tokens de entrada e o `gpt-6-luna` custa US$ 0,10, uma diferença de 100 vezes. Um agente que fica no modelo mais caro em todas as tarefas paga essa taxa também nos trabalhos pequenos, então renomear uma variável custa o mesmo por token que projetar uma migração. Um relatório de gastos entrega o total. O AgentFare também estima quanto desse total um modelo mais barato provavelmente teria economizado. O `advise` olha para trás, sobre as suas sessões, e recalcula cada uma em um modelo mais barato quando ela parece pequena o bastante. O `run` olha para a frente: escolhe um modelo para uma tarefa a partir do prompt e do tamanho do repositório, mostra a escolha e uma estimativa de custo, e só inicia o seu agente depois de você confirmar. As economias são estimativas e o projeto está em alfa, então leia as [Limitações](#limitações) antes de agir com base em um número.

![Gravação do terminal com agentfare init, summary, advise e uma simulação de run em sessões inventadas](docs/images/demo.gif)

## Teste em 10 segundos

O `agentfare demo` roda o `summary` e o `advise` de verdade em 45 sessões inventadas que vêm dentro do pacote, então você não precisa de nenhum log seu. Ele nunca lê as pastas dos seus agentes nem o `~/.agentfare`, grava só em um diretório temporário e não abre nenhuma conexão de rede. A primeira linha da saída diz que os dados são sintéticos.

```sh
uvx --from git+https://github.com/FernandoSLuz/agentfare agentfare demo
```

O `uvx` vem com o uv ([como instalar o uv](https://docs.astral.sh/uv/getting-started/installation/)). Ele roda o AgentFare em um ambiente descartável e não instala nada. Com o AgentFare instalado (veja o [início rápido](#início-rápido)), o comando é `agentfare demo`:

```sh
agentfare demo                          # spend, top 3 pieces of advice, next steps
agentfare demo --keep ./agentfare-demo  # keep the invented data to explore it
agentfare demo --report week.html       # also write the report of the demo week
```

## Início rápido

São três passos: instalar, rodar o `agentfare init` uma vez e olhar sua conta e sua economia. Você precisa do Python 3.11 ou mais novo, de Linux ou macOS e de pelo menos um entre Claude Code, Codex CLI ou Gemini CLI com algum histórico.

### 1. Instale

O AgentFare ainda não está no PyPI, então todos os comandos abaixo o instalam a partir do GitHub, o que exige o git na sua máquina. O uv é o jeito mais rápido: ele mantém o AgentFare em um ambiente próprio, coloca o `agentfare` no seu PATH e consegue baixar um Python 3.11 ou mais novo quando o seu é mais antigo ([como instalar o uv](https://docs.astral.sh/uv/getting-started/installation/)).

```sh
uv tool install git+https://github.com/FernandoSLuz/agentfare
agentfare --version
```

O [docs/GETTING-STARTED.pt-BR.md](docs/GETTING-STARTED.pt-BR.md#1-instale) traz as instalações com o pipx, com o pip e a partir de um clone, o que fazer quando o shell responde `command not found` e como atualizar e desinstalar.

### 2. Configure com agentfare init

Rode uma vez. Ele encontra as pastas de logs dos três agentes, diz o que achou, lê os logs para um banco de dados local e imprime o seu total e a maior economia que enxerga. Em um histórico grande, a leitura leva cerca de um minuto.

```sh
agentfare init
```

Antes de ler qualquer coisa, o `init` imprime as pastas que vai olhar e diz que guarda só metadados e contagens de tokens, nunca prompts, respostas ou conteúdo de arquivos, e que não altera nada nessas pastas. Rodar de novo é seguro: só os logs novos ou alterados são lidos, e um arquivo de configuração existente nunca é sobrescrito.

### 3. Veja sua conta e sua economia

```sh
# spend by model, project and day
agentfare summary
# where a cheaper model would have done the job
agentfare advise
# the weekly report as one self-contained page
agentfare report --format html -o week.html
# the model the router picks for a task, without starting anything
agentfare run --dry-run -- claude -p "fix the typo in the README"
```

O `summary` soma o que você gastou. O `advise` lista as sessões em que um modelo mais barato provavelmente teria dado conta do trabalho, com um motivo de uma linha para cada uma. O `report` gera a página que você pode publicar ou guardar. O `run --dry-run` mostra o que o roteador escolheria para uma tarefa antes de você começá-la; sem o `--dry-run`, ele pede confirmação e depois inicia o seu agente com esse modelo. As [capturas de tela](docs/SCREENSHOTS.pt-BR.md) mostram o que cada um imprime, e a [Configuração em 60 segundos](docs/CONFIGURATION.pt-BR.md#configuração-em-60-segundos) cobre os ajustes que as pessoas mudam primeiro.

## O que você recebe

* Um comando, o `agentfare init`, encontra as pastas de logs dos seus agentes, lê tudo e imprime o seu total. O `agentfare doctor` confere a instalação, a configuração, as pastas, o banco de dados e os preços, e dá uma correção para cada linha que não está ok.
* Ele calcula o preço de cada sessão a partir da contagem de tokens, em microcentavos inteiros, usando uma tabela YAML que registra a página de origem e a data de cada preço. Você pode substituir qualquer preço.
* O dinheiro pertence ao momento em que foi gasto. Uma sessão que atravessa a meia-noite ou o limite de uma semana é dividida entre os dias e as semanas em que rodou, então `summary`, `sessions`, `models`, `advise` e `report` concordam para o mesmo período.
* O `advise` recalcula cada sessão passada em um modelo mais barato quando ela parece pequena o bastante, com os sinais por trás da decisão em uma linha. O `run` escolhe um modelo para a próxima tarefa e só inicia o seu agente depois de você confirmar. Os dois usam alguns limites que você pode ler e mudar na configuração, e nenhum usa um modelo de IA.
* Um relatório semanal em markdown do GitHub ou em uma página HTML autocontida, nos temas claro e escuro.
* Um modelo sem preço verificado fica fora de todo total em dólar e é nomeado em um aviso, então um total nunca esconde uma lacuna.
* `--json` em todo comando de relatório, com chaves estáveis e dinheiro como `{"cents": ..., "ucents": ...}`. A saída que não vai para um terminal não tem códigos de cor.
* Só local. As sessões vão para um arquivo SQLite, não existe telemetria, e o `agentfare prices --refresh` é o único comando que abre uma conexão.
* O `run` funciona com qualquer comando de agente, não só com os três cujos logs ele sabe ler. Adicione o seu em `agents:` na configuração.

## Limitações

Os números do AgentFare são estimativas. Leia esta lista antes de agir com base em um deles.

* As economias são estimativas. Elas recalculam as mesmas contagens de tokens em outro modelo, então tokenizadores, novas tentativas, raciocínio e cache podem mover o custo real em qualquer direção. A qualidade das respostas não é medida de modo algum. Veja [O que o roteador não mede](docs/CONFIGURATION.pt-BR.md#o-que-o-roteador-não-mede).
* Os valores em dólar são os preços de tabela da API do provedor aplicados aos tokens dos seus logs. Em uma assinatura de preço fixo, eles mostram o que o mesmo uso custaria pela API, o que ajuda a comparar sessões e modelos e não é a sua fatura.
* O `advise` compara preços e não verifica o que o seu agente consegue rodar. Por padrão, ele compara as sessões leves e médias de todos os agentes com o `gpt-6.1-sol`, que um agente de outro fornecedor normalmente não consegue rodar. Aponte `router.recommend` para um modelo que o seu próprio agente suporte (veja [Ajustes](docs/CONFIGURATION.pt-BR.md#ajustes)).
* Os limites padrão são os tercis arredondados de 470 sessões com prompts de uma máquina (Claude Code e Codex CLI). Confira-os contra a sua própria distribuição antes de confiar nos níveis.
* Threads de subagente dominam a contagem de sessões do Codex. Na máquina em que os padrões foram calibrados, 87% de 2.170 sessões do Codex eram threads de subagente ou de revisão automática que ninguém iniciou. Elas estão nos totais, e você não escolheu o modelo delas.
* Os preços são um instantâneo: cada linha traz a data em que foi lida, a mais antiga 2026-09-30, e alguns deles expiram em datas nomeadas (veja [Fontes de preços](docs/PRICES.pt-BR.md#fontes-de-preços)).
* O Claude cobra algumas chamadas que ele nunca escreve no log da sessão, como geração de títulos, resumos e compactação, então sessões curtas do Claude podem aparecer abaixo do real. Requisições de busca na web (US$ 0,01 cada) também não têm preço.
* As chamadas que o Gemini CLI faz fora do chat (o roteador dele, resumos de compactação, ferramentas de web) não estão nos arquivos de sessão e, portanto, nem nos totais.
* O `codex-auto-review` não tem preço publicado, então o gasto dele fica fora de todo total em dólar até você mesmo definir um preço.
* Sobretaxas de contexto longo, modo rápido, preços de lote e regionais e tarifas de armazenamento de cache não são modelados. A tabela guarda o nível base.
* O autor só usou o AgentFare no Linux. O CI roda a suíte de testes em Ubuntu e macOS, e o macOS não foi testado à mão. O Windows não é um alvo.

O [docs/LIMITATIONS.pt-BR.md](docs/LIMITATIONS.pt-BR.md) traz o resto da lista: velocidade e atualidade, plataformas e estado do projeto, e os detalhes finos.

## Documentação

| Página | O que tem nela |
|---|---|
| [docs/GETTING-STARTED.pt-BR.md](docs/GETTING-STARTED.pt-BR.md) | O início rápido completo, os requisitos e onde o AgentFare lê, e os agentes suportados |
| [docs/SCREENSHOTS.pt-BR.md](docs/SCREENSHOTS.pt-BR.md) | Para onde o dinheiro foi, onde um modelo mais barato teria dado conta, a escolha de um modelo antes de a tarefa começar e o relatório semanal |
| [docs/HOW-IT-WORKS.pt-BR.md](docs/HOW-IT-WORKS.pt-BR.md) | O diagrama, a privacidade, o dinheiro atribuído a quando foi gasto, o dinheiro como inteiro e os preços não verificados |
| [docs/COMMANDS.pt-BR.md](docs/COMMANDS.pt-BR.md) | A referência de comandos com exemplos de saída, e o uso com qualquer agente, em scripts e no CI |
| [docs/CONFIGURATION.pt-BR.md](docs/CONFIGURATION.pt-BR.md) | A configuração em 60 segundos, como o roteador decide, todas as chaves de configuração, o que o roteador não mede e os ajustes |
| [docs/PRICES.pt-BR.md](docs/PRICES.pt-BR.md) | A tabela de preços, como substituir preços e como conferir os preços |
| [docs/LIMITATIONS.pt-BR.md](docs/LIMITATIONS.pt-BR.md) | Todas as limitações conhecidas |
| [docs/FAQ.pt-BR.md](docs/FAQ.pt-BR.md) | O `agentfare doctor` e as respostas para os problemas comuns |
| [docs/ROUTING.md](docs/ROUTING.md) | As tabelas completas do roteador e a história de como os padrões foram calibrados |
| [docs/PRICING-SOURCES.md](docs/PRICING-SOURCES.md) | O que foi lido onde para a tabela de preços, e o que é ambíguo |
| [docs/LOG-FORMATS.md](docs/LOG-FORMATS.md) | Os tipos de registro, o mapeamento de tokens, as regras de deduplicação e as peculiaridades de cada formato de log |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | O mapa de módulos e as invariantes |
| [docs/DEMO.md](docs/DEMO.md) | Os dados da demo, as imagens e o GIF, e como desenhá-los de novo |

## Perguntas frequentes e solução de problemas

Comece pelo `agentfare doctor`. Ele confere a instalação, a configuração, as pastas de logs, o banco de dados, a tabela de preços e o seu ambiente, imprime `ok`, `warn` ou `fail` para cada item e dá uma correção concreta para toda linha que não está `ok`. Ele só olha: não abre nenhum arquivo de log, não grava nada e não usa a rede. O [docs/FAQ.pt-BR.md](docs/FAQ.pt-BR.md) traz as respostas para os problemas comuns.

Se nada disso ajudar, [abra uma issue](https://github.com/FernandoSLuz/agentfare/issues/new/choose) e cole o `agentfare doctor --json` com o seu nome de usuário trocado. Nunca cole os seus logs.

## Contribuir, segurança e changelog

* O [CONTRIBUTING.md](CONTRIBUTING.md) cobre a configuração de desenvolvimento, os testes, as invariantes e como adicionar um preço de modelo, um parser ou um comando. Uma mudança na saída, na tabela de preços ou nos padrões da configuração também precisa do `python tests/test_readme.py --write`, que reconstrói as tabelas geradas e os blocos de saída das páginas em `docs/`.
* O [docs/DEMO.md](docs/DEMO.md) descreve os dados da demo, as imagens e o GIF, e como desenhá-los de novo.
* O [SECURITY.md](SECURITY.md) diz como relatar uma vulnerabilidade em particular. O [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) define as regras básicas dos espaços do projeto.
* O [CHANGELOG.md](CHANGELOG.md) lista o que mudou em cada versão.

## Licença

O AgentFare é distribuído sob a licença MIT, veja o [LICENSE](LICENSE).

<!-- public-repo-support:start -->
Apoie este projeto: [Buy me a coffee](https://www.buymeacoffee.com/fernandosluz).
<!-- public-repo-support:end -->
