[English](GETTING-STARTED.md) | **Português (Brasil)**

# Primeiros passos

## Início rápido

São três passos: instalar, rodar o `agentfare init` uma vez e olhar sua conta e sua economia. Você precisa do Python 3.11 ou mais novo, de Linux ou macOS e de pelo menos um entre Claude Code, Codex CLI ou Gemini CLI com algum histórico.

### 1. Instale

O AgentFare ainda não está no PyPI, então todos os comandos abaixo o instalam a partir do GitHub, o que exige o git na sua máquina. O uv é o jeito mais rápido: ele mantém o AgentFare em um ambiente próprio, coloca o `agentfare` no seu PATH e consegue baixar um Python 3.11 ou mais novo quando o seu é mais antigo ([como instalar o uv](https://docs.astral.sh/uv/getting-started/installation/)).

```sh
uv tool install git+https://github.com/FernandoSLuz/agentfare
```

O pipx faz o mesmo trabalho:

```sh
pipx install git+https://github.com/FernandoSLuz/agentfare
```

Com o pip puro, use um ambiente virtual (muitos sistemas recusam uma instalação do pip em todo o sistema) e ative-o sempre que quiser rodar o AgentFare:

```sh
python3 -m venv ~/.venvs/agentfare
. ~/.venvs/agentfare/bin/activate
pip install git+https://github.com/FernandoSLuz/agentfare
```

Confira se ele roda:

```sh
agentfare --version
```

Se o shell responder `command not found`, a pasta que o instalador usa não está no seu PATH. O `uv tool update-shell` ou o `pipx ensurepath` resolve; depois abra um novo terminal. Até lá, rode `~/.local/bin/agentfare`, onde o uv e o pipx põem o comando por padrão. Com a instalação pelo pip, ative o ambiente dela ou rode `~/.venvs/agentfare/bin/agentfare`.

Quem contribui instala a partir de um clone. O [CONTRIBUTING.md](../CONTRIBUTING.md) tem a configuração completa de desenvolvimento.

```sh
git clone https://github.com/FernandoSLuz/agentfare
cd agentfare
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
```

Para atualizar, rode a linha que corresponde a como você instalou. Um banco de dados gravado por uma versão mais antiga é atualizado no próprio lugar na próxima vez que um comando o abrir.

```sh
uv tool upgrade agentfare
pipx upgrade agentfare
pip install --upgrade git+https://github.com/FernandoSLuz/agentfare
```

Para desinstalar:

```sh
uv tool uninstall agentfare
pipx uninstall agentfare
pip uninstall agentfare
```

Desinstalar deixa o `~/.agentfare` (seu banco de dados e sua configuração) onde está. O [FAQ](FAQ.pt-BR.md) explica como apagá-lo.

O autocompletar com Tab fica desligado até você pedir. O `agentfare --install-completion` o instala para o seu shell atual editando os arquivos de inicialização desse shell, e o `agentfare --show-completion` imprime o script para você colocá-lo onde quiser. Nenhum outro comando mexe em arquivos do shell.

### 2. Configure com agentfare init

Rode uma vez. Ele encontra as pastas de logs dos três agentes, diz o que achou, lê os logs para um banco de dados local e imprime o seu total e a maior economia que enxerga. Em um histórico grande, a leitura leva cerca de um minuto.

```sh
agentfare init
```

![Captura de tela do terminal com agentfare init em logs inventados: as pastas do Claude Code, do Codex CLI e do Gemini CLI que ele achou, 45 arquivos de log lidos, US$ 193,96 gastos, uma economia possível de US$ 41,55 e os próximos passos](images/init.png)

A captura é do `init` nas sessões inventadas da demo. A sua mostra as suas pastas e os seus números. Antes de ler qualquer coisa, o `init` imprime as pastas que vai olhar e diz que guarda só metadados e contagens de tokens, nunca prompts, respostas ou conteúdo de arquivos, e que não altera nada nessas pastas. Rodar de novo é seguro: só os logs novos ou alterados são lidos, e um arquivo de configuração existente nunca é sobrescrito.

```sh
agentfare init --dry-run        # only look, change nothing
agentfare init --write-config   # also write ~/.agentfare/config.yaml
agentfare doctor                # check the setup, get a fix for what is off
```

O AgentFare funciona sem arquivo de configuração, então o `--write-config` é opcional. Se o `init` não achar nenhuma sessão, ele avisa e aponta o `agentfare doctor` (o que está errado e como consertar), o `sources` na configuração (onde procurar quando o seu agente guarda os logs em outro lugar) e o `agentfare demo`.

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

O `summary` soma o que você gastou. O `advise` lista as sessões em que um modelo mais barato provavelmente teria dado conta do trabalho, com um motivo de uma linha para cada uma. O `report` gera a página que você pode publicar ou guardar. O `run --dry-run` mostra o que o roteador escolheria para uma tarefa antes de você começá-la; sem o `--dry-run`, ele pede confirmação e depois inicia o seu agente com esse modelo. As [capturas de tela](SCREENSHOTS.pt-BR.md) mostram o que cada um imprime, e a [Configuração em 60 segundos](CONFIGURATION.pt-BR.md#configuração-em-60-segundos) cobre os ajustes que as pessoas mudam primeiro.

## Requisitos e onde o AgentFare lê

* Python 3.11 ou mais novo. A suíte de testes já rodou no 3.11, no 3.12 e no 3.14, e o CI cobre do 3.11 ao 3.14.
* Linux ou macOS. O CI roda em Ubuntu e macOS, e o autor só usou o AgentFare no Linux (veja as [Limitações](LIMITATIONS.pt-BR.md)).
* Um ou mais entre Claude Code, Codex CLI ou Gemini CLI, com histórico de sessões na mesma máquina. O `agentfare run` também precisa do comando do agente no seu PATH.
* Quatro dependências de execução: Typer, Rich, PyYAML e Jinja2. O banco de dados é o SQLite da biblioteca padrão do Python.

O AgentFare varre estas pastas, de forma recursiva:

| Agente | Pastas padrão | Movidas com |
|---|---|---|
| Claude Code | `~/.claude/projects` | `CLAUDE_CONFIG_DIR` (a pasta `projects` dele) |
| Codex CLI | `~/.codex/sessions` e `~/.codex/archived_sessions` | `CODEX_HOME` (`sessions` e `archived_sessions`) |
| Gemini CLI | `~/.gemini/tmp` | `GEMINI_CLI_HOME` (`.gemini/tmp` dentro dela) |

Uma entrada `sources:` na configuração substitui essas pastas para um agente ([Configuração em 60 segundos](CONFIGURATION.pt-BR.md#configuração-em-60-segundos)). Ele só lê arquivos e nunca altera nada nessas pastas. Os dados dele ficam em `~/.agentfare` (o `AGENTFARE_HOME` ou o `--home` movem essa pasta).

## Agentes suportados

Estas são as versões contra as quais os parsers foram escritos. O [docs/LOG-FORMATS.md](LOG-FORMATS.md) tem os tipos de registro, o mapeamento de tokens, as regras de deduplicação e as peculiaridades de cada formato.

| Agente | Versão | Onde ficam os logs | Um arquivo é |
|---|---|---|---|
| Claude Code | 2.1.284 | `~/.claude/projects/<encoded-cwd>/<session-uuid>.jsonl` | Uma sessão, com as transcrições de subagente incorporadas |
| Codex CLI | 0.159.0 | `~/.codex/sessions/YYYY/MM/DD/rollout-<timestamp>-<thread-uuid>.jsonl` e `~/.codex/archived_sessions/` | Uma thread, incluindo threads de subagente e de revisão automática |
| Gemini CLI | 0.60.0 | `~/.gemini/tmp/<project>/chats/session-<UTC minute>-<first 8 characters of the session id>.jsonl` | Uma sessão, com as transcrições de subagente incorporadas |

Os parsers do Claude Code e do Codex CLI foram construídos e conferidos contra logs reais dessas versões (204 sessões do Claude Code e 2.170 threads do Codex em uma máquina). O parser do Gemini CLI segue o código-fonte do próprio CLI e o gravador de sessões dele, porque os únicos logs reais do Gemini disponíveis não continham conversas. O tratamento de tokens dele é, portanto, conferido só contra esse código-fonte e contra os dados de teste sintéticos.

Um agente personalizado pode ser roteado com o `agentfare run`, mas os logs dele não podem ser lidos sem um parser: o [docs/LOG-FORMATS.md](LOG-FORMATS.md#adding-an-agent) mostra como adicionar um.
