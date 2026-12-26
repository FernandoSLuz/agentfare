[English](COMMANDS.md) | **Português (Brasil)**

# Comandos

## Referência de comandos

As saídas abaixo vêm das três sessões sintéticas em [`tests/fixtures/`](../tests/fixtures/) (uma por agente), impressas com `COLUMNS=100`. Elas são pequenas o bastante para serem conferidas à mão e não são as sessões inventadas das capturas de tela. [Reproduza estas saídas](#reproduza-estas-saídas) mostra como obtê-las na sua máquina, e um teste falha quando elas se afastam da saída real. Cada valor em dólar é calculado à mão, token por token, em [`tests/fixtures/EXPECTED.md`](../tests/fixtures/EXPECTED.md).

### Todos os comandos

```sh
agentfare init                          # find your logs, read them, show the total
agentfare doctor                        # check the setup, get a fix for each problem
agentfare demo                          # try it on 45 invented sessions
agentfare ingest                        # scan the logs now (--json: as data)
agentfare summary                       # spend by model, project and day
agentfare summary --week                # only the current ISO week
agentfare summary --since 2026-09-01    # from that day on (--until ends a range)
agentfare summary --project acme-shop   # one project, matched in any case
agentfare summary --top 5               # the 5 biggest projects and 5 latest days
agentfare sessions --sort cost -n 10    # the ten dearest sessions
agentfare models                        # ranking with effective and list price
agentfare advise                        # where a cheaper model would have done it
agentfare advise --all                  # every session, also those in the totals
agentfare report --format md            # the weekly report as markdown on stdout
agentfare report --format html -o week.html
agentfare run --dry-run -- claude -p "fix the typo in the README"
agentfare config --init                 # write ~/.agentfare/config.yaml
```

<details>
<summary>Períodos, filtros e terminais estreitos</summary>

O cabeçalho de todo relatório nomeia o seu período: `all time`, `week 2026-09-28 .. 2026-10-04`, `from 2026-09-01`, `up to 2026-09-30` ou `2026-09-01 .. 2026-09-30`. Os dias são escritos `YYYY-MM-DD` e seguem o seu `timezone`, e uma visão por período contém o dinheiro gasto dentro dele, o que `summary` e `models` dizem sob o cabeçalho. `--agent claude` (ou `codex`, `gemini`) mantém um agente. Quando o `--project` não corresponde a nenhum projeto, o resultado vazio lista os nomes que começam com ele ou o contêm, depois os que se escrevem quase como ele (ou os seus maiores projetos), em vez de só dizer que nada foi encontrado. A correspondência ignora maiúsculas e minúsculas e as tabelas listam os nomes como estão escritos, então `work` e `Work` são duas linhas que o `--project work` encontra juntas.

O `summary --top N` (10 por padrão) mostra os N maiores projetos e os N dias mais recentes e dobra o resto em uma linha como `2 more (total $0.98)`. Ele só dobra quando isso esconde pelo menos duas linhas, o título da tabela então diz `(top 5 by spend)` ou `(latest 5 days)`, o `--top 0` lista todas as linhas, e o `--json` sempre lista. As tabelas são feitas para 80 colunas. Em um terminal mais estreito, o nome de um modelo ou projeto é cortado no fim com reticências, nunca para o mesmo texto de outra linha, depois as colunas menos úteis são omitidas com uma linha que diz quais (o `--json` tem tudo), e nenhum número é cortado.

</details>

### Livro-caixa de trabalho local

```sh
agentfare local --since 2026-12-01
```

Separa provedores locais (configurados em `local.providers`) do gasto pago em API, mostra o valor equivalente em API quando `local.reference_model` (ou `--reference-model`) está configurado e informa o custo local declarado ou `local cost not configured`.

### Lendo os logs

Todo comando que lê dados varre os logs antes quando algo mudou, então você raramente precisa iniciar uma varredura por conta própria.

<details>
<summary>Como a varredura funciona, <code>agentfare ingest</code> e <code>--no-ingest</code></summary>

O primeiro comando que precisa de dados varre `~/.claude/projects`, `~/.codex/sessions`, `~/.codex/archived_sessions` e `~/.gemini/tmp` e preenche o banco de dados. Se você mudou o diretório de dados de um agente, a variável de ambiente própria do agente é seguida: `CLAUDE_CONFIG_DIR` (a pasta `projects` dele), `CODEX_HOME` (`sessions` e `archived_sessions`) e `GEMINI_CLI_HOME` (`.gemini/tmp` dentro dela). Uma entrada `sources:` na configuração as substitui. Em um histórico grande, essa primeira varredura leva cerca de um minuto, e isso é dito no stderr: `first run: reading your agent logs into a local database; this can take a minute`. Um agente cuja varredura passa de dois segundos acrescenta `still reading <agent> logs...` uma vez. As execuções seguintes processam só os arquivos que mudaram, e todos os arquivos de novo quando você muda o `idle_gap_minutes` ou instala uma versão que lê os logs de outro jeito, para que os números nunca descrevam ajustes antigos. Quando uma varredura gravou algo, o comando de relatório imprime `ingested 3 new/updated sessions` no stderr antes das suas tabelas.

O `agentfare ingest` roda a varredura sozinho (`--full` lê tudo de novo, `--agent claude` varre um agente, `--json` imprime o resultado como dados) e diz o que fez, por exemplo `read 12 session records from 14 files (14 parsed, 0 unchanged); the database holds 11 distinct sessions`. Uma sessão encontrada em mais de um arquivo, digamos um log arquivado e a cópia ativa dele, é guardada uma vez, a partir da cópia com mais tokens, e um aviso conta essas sessões: `1 session appears in more than one log file; the copy with the most tokens was kept`. Um log que não pode ser lido é nomeado no stderr com o erro do sistema operacional (`PermissionError: Permission denied`), a varredura continua com os outros arquivos, e a última linha do `ingest` diz quantos arquivos falharam. Um log comprimido do Codex (`.jsonl.zst`) é lido com o `compression.zstd` da biblioteca padrão no Python 3.14 ou mais novo e com o `backports.zstd` no Python 3.11 a 3.13; quando nenhum dos dois está instalado, ele é contado e fica de fora, e um aviso diz quantos: `2 compressed logs were not read: decompressing them needs Python 3.14 or newer, or backports.zstd, and this is Python 3.12. Their sessions are missing from every total`. O objeto do `--json` tem as chaves `files_seen`, `files_parsed`, `files_unchanged`, `sessions_read` (registros), `sessions_stored` (sessões distintas gravadas por esta execução), `by_agent`, `database` (`path` e `sessions`, todas as sessões distintas que ele guarda), `missing_roots`, `errors`, `files_failed`, `duplicate_sessions` e `files_unsupported` (os logs comprimidos que ficaram de fora).

O `--no-ingest` global pula a varredura e abre um banco de dados existente da versão atual somente para leitura, de modo que um arquivo em que você não pode gravar ainda responde. Em um banco que acabou de ser atualizado e ainda não foi relido, ele diz uma vez no stderr `database upgraded: day and week splits are approximate until agentfare ingest has re-read your logs`. Se o banco não tem nenhuma sessão, um resultado vazio aponta o `agentfare ingest` e o `agentfare config`, que lista os diretórios de log em que ele procura e marca os que faltam. Caso contrário, ele diz quais datas têm dados, por exemplo `data exists from 2026-08-01 to 2026-09-30`.

</details>

### Exemplos de saída

<details>
<summary><code>agentfare summary</code> calcula o preço das sessões e as soma por modelo, projeto e dia</summary>

<!-- run: agentfare summary -->
```
AgentFare summary: all time
3 sessions, 3 projects, 4 models, total spend $3.63

Spend by model
                                       Cache  Cache
Agent   Model             Sess  Input   read  write  Output     Cost  Share
───────────────────────────────────────────────────────────────────────────
claude  claude-opus-5-5      1  39.2k   3.1M   155k   42.9k    $2.59  71.4%
codex   gpt-6-astra          1  40.0k  60.0k      0    6.0k    $0.76  20.9%
gemini  gemini-2.5-pro       1  92.0k  80.0k      0    9.5k    $0.22   6.1%
claude  claude-haiku-4-5     1   4.7k   120k  18.0k    2.2k  $0.0592   1.6%
───────────────────────────────────────────────────────────────────────────
Total                        3   176k   3.3M   173k   60.6k    $3.63   100%
a session that used several models counts once per model; the Total row counts it once

Spend by project
                             Cache  Cache
Project         Sess  Input   read  write  Output   Cost  Share
───────────────────────────────────────────────────────────────
acme-shop          1  43.9k   3.2M   173k   45.1k  $2.65  73.0%
fake-repo          1  40.0k  60.0k      0    6.0k  $0.76  20.9%
demo-notes-app     1  92.0k  80.0k      0    9.5k  $0.22   6.1%
───────────────────────────────────────────────────────────────
Total              3   176k   3.3M   173k   60.6k  $3.63   100%

Spend by day
                         Cache  Cache
Day         Sess  Input   read  write  Output   Cost  Share
───────────────────────────────────────────────────────────────────────
2026-09-28     1  43.9k   3.2M   173k   45.1k  $2.65  73.0%  ██████████
2026-09-29     1  40.0k  60.0k      0    6.0k  $0.76  20.9%  ███
2026-09-30     1  92.0k  80.0k      0    9.5k  $0.22   6.1%  █
───────────────────────────────────────────────────────────────────────
Total          3   176k   3.3M   173k   60.6k  $3.63   100%
```

</details>

<details>
<summary><code>agentfare advise</code> compara cada sessão com um modelo mais barato</summary>

<!-- run: agentfare advise -->
```
AgentFare advise: all time
3 sessions, 1 with a switch advised

1. session 7c8d9e0f: you spent $0.76 on gpt-6-astra → gpt-6.1-sol would likely have handled this for
   ~$0.1460 (5.2x cheaper)
   codex, fake-repo, 2026-09-29: score 2/10 (light): files_touched 2 +1, active_minutes 10 +1
2 more sessions where no switch is advised (heavy, already cheaper, no verified price): $2.87 spent;
--all lists them.

Router savings (per ISO week)
Week      Sess  Switched   Actual   Router    Saved  Saved %
────────────────────────────────────────────────────────────
2026-W40     3         1  $3.6310  $3.0170  $0.6140    16.9%
────────────────────────────────────────────────────────────
Total        3         1  $3.6310  $3.0170  $0.6140    16.9%
Of the saving, $0.6140 (100%) comes from sessions with prompts and $0.00 (0.0%) from sub-agent or
background threads with 0 prompts.
Sess fully priced sessions, Switched sessions with an advised switch, Router the same spend with
every advised switch applied

Note: Each estimate re-prices the same token counts on the recommended model. Tokenizers and caching
differ and answer quality is not measured, so read it as a hint, not a promise.
```

A sessão do Codex custou $0.76 no `gpt-6-astra`. Os mesmos tokens no `gpt-6.1-sol` custam $0.146, ou seja, 5,2 vezes menos, então o `advise` sugere a troca. A sessão do Claude Code teve pontuação 7 de 10 (pesada) e é mantida como está, e a sessão do Gemini CLI já custa menos que o `gpt-6.1-sol`. A tabela semanal soma tudo: $0.614 de $3.63, ou 16,9%, e a linha abaixo dela diz quanto disso veio de sessões que você iniciou e quanto veio de threads de subagente ou de segundo plano. Cada valor recalcula os mesmos tokens em outro modelo. Se esse modelo teria dado conta do trabalho não é medido (veja as [Limitações](LIMITATIONS.pt-BR.md)).

</details>

<details>
<summary><code>agentfare sessions</code> lista uma linha por sessão, a mais recente primeiro</summary>

Os contadores são prompts, chamadas de ferramentas, arquivos tocados e erros de ferramentas, e um `+1` depois do modelo significa que a sessão usou mais um modelo. Em uma visão por período (`--week`, `--since`, ...), uma sessão que atravessa a borda do período mostra só o que gastou dentro dele, e um `*` depois do custo avisa isso:

<!-- run: agentfare sessions -->
```
AgentFare sessions: all time

Date  Agent  ID       Project        Model              Active Prm Tool File Err Tokens  Cost
─────────────────────────────────────────────────────────────────────────────────────────────
09-30 gemini 4a6e8f10 demo-notes-app gemini-2.5-pro      9m55s   3    7    2   1   182k $0.22
09-29 codex  7c8d9e0f fake-repo      gpt-6-astra        10m00s   1    5    2   1   106k $0.76
09-28 claude a1c7e402 acme-shop      claude-opus-5-5 +1  1h38m   5   46   10   5   3.5M $2.65
Prm prompts, Tool tool calls, File files touched, Err tool errors
showing 3 of 3 sessions, total $3.63
```

</details>

<details>
<summary><code>agentfare models</code> ordena os modelos por gasto</summary>

Ele coloca o preço que você efetivamente pagou por milhão de tokens ao lado do preço de tabela:

<!-- run: agentfare models -->
```
AgentFare models: all time
4 models, 3 sessions, total spend $3.63

                                                              Blended  List in  List out
#  Model             Provider   Sess  Tokens    Spend  Share     $/1M     $/1M      $/1M
────────────────────────────────────────────────────────────────────────────────────────
1  claude-opus-5-5   anthropic     1    3.3M    $2.59  71.4%  $0.7813    $4.00    $20.00
2  gpt-6-astra       openai        1    106k    $0.76  20.9%    $7.17   $10.00    $50.00
3  gemini-2.5-pro    google        1    182k    $0.22   6.1%    $1.21    $1.50     $7.50
4  claude-haiku-4-5  anthropic     1    145k  $0.0592   1.6%  $0.4086    $1.00     $5.00
```

</details>

<details>
<summary><code>agentfare run --dry-run</code> mostra a decisão do roteador sem iniciar nada</summary>

Sem o `--dry-run`, o mesmo painel vai para o stderr, você confirma, e o agente inicia com o modelo escolhido:

<!-- run: agentfare run --dry-run -- claude -p "fix the typo in the README" -->
```
╭─ agentfare run (dry run) ────────────────────────────────────────────────────────────────────────╮
│ agent     claude                                                                                 │
│ prompt    26 chars, from the command line                                                        │
│ tier      light (score 0)                                                                        │
│           - light keywords typo, readme: -3                                                      │
│           - medium keyword fix: +1                                                               │
│ model     claude-sonnet-5-5 (router pick)                                                        │
│ estimate  ~$0.3125 on claude-sonnet-5-5, typical light task (no history yet)                     │
│ baseline  ~$0.5050 on claude-opus-5-5 (your most used claude model in the last 30 days, since    │
│           2026-08-31)                                                                            │
│ saving    ~$0.1925 (38.1% less than the baseline)                                                │
│ command   claude --model claude-sonnet-5-5 -p '<prompt: 26 chars>'                               │
╰──────────────────────────────────────────────────────────────────────────────────────────────────╯
```

</details>

### O relatório semanal

O relatório semanal é markdown do GitHub ou uma página HTML autocontida.

<details>
<summary>Opções, privacidade dos nomes de projeto e como a manchete é redigida</summary>

O `--format md` imprime markdown do GitHub e o `--format html` grava uma página autocontida, sem script e sem referência à rede (o `-o -` imprime qualquer um dos dois no stdout em vez de gravar um arquivo). O `--week-of 2026-W39` escolhe a semana (o padrão é a última semana com gasto), e os nomes de projeto aparecem como `Project A`, `Project B`, a menos que você passe `--show-projects`, porque relatórios costumam ser publicados. A manchete abre com a economia nas sessões que você mesmo iniciou: `In sessions you prompted yourself, a cost router would have saved 16.9% ($0.61) of the $3.63 they cost`. Esse é o número para citar, porque você escolheu o modelo dessas sessões. O número de todas as sessões vem em segundo lugar e é rotulado como incluindo threads de subagente e de segundo plano, cujo modelo ninguém escolheu. Quando algumas sessões só têm preço parcial (um modelo sem preço verificado), cada porcentagem informa a sua base, por exemplo `of the $48.00 that could be compared`, e quando nenhuma das sessões que você iniciou pôde ser comparada, o relatório diz isso e dá apenas o número de todas as sessões. Uma semana que ainda não terminou diz `Week in progress` em vez de uma variação percentual em relação à última.

</details>

### Reproduza estas saídas

As saídas acima precisam de um diretório de dados descartável, de um relógio congelado e da configuração dos dados de exemplo. Rode isto a partir do clone:

```sh
export AGENTFARE_HOME=$(mktemp -d)
export AGENTFARE_NOW=2026-09-30T12:00:00Z
export AGENTFARE_CONFIG=$PWD/tests/fixtures/config.yaml
export COLUMNS=100
agentfare summary
```

O exemplo do `run` conta os arquivos sob o diretório atual, então comece por um diretório pequeno. O clone em si tem mais de 200 arquivos, que é onde a regra de tamanho do repositório começa a somar pontos, e o painel ganharia uma linha `repo has ... files`. Rodar `cd "$(mktemp -d)"` antes do `agentfare run` resolve, porque o `AGENTFARE_CONFIG` é um caminho absoluto. O `run` só lê o banco de dados e nunca o cria, então rode o `agentfare summary` (ou o `ingest`) primeiro, como acima, para dar a ele o histórico em que o painel mostrado nesta página se baseia. O `bash scripts/demo.sh` roda o passeio completo com os mesmos ajustes.

## Usando com qualquer agente

O `agentfare run` envolve qualquer comando de agente. Tudo depois de `--` é o comando, repassado sem alteração, exceto por uma flag de modelo acrescentada:

```sh
agentfare run -- claude -p "refactor the billing module"
agentfare run -- codex exec "rename the helper in notes.py"
agentfare run -- gemini -p "add a docstring to parse()"
agentfare run --prompt-file task.md -- claude       # a prompt the command line lacks
agentfare run --force-model claude-opus-5-5 -- claude
agentfare run --yes -- claude -p "fix the typo"     # no question, for no terminal
```

<details>
<summary>O que o run imprime, como pergunta, como esconde argumentos e os seus códigos de saída</summary>

O painel de decisão vai para o stderr, então a saída do próprio agente continua limpa, e o `--dry-run` o imprime no stdout e para (o `--dry-run --json` o imprime como dados). O `run` nunca lê os seus logs e nunca cria o banco de dados, então é instantâneo: ele só lê o histórico que um `ingest`, um `summary` ou outro comando de relatório anterior gravou, o que significa que a estimativa e a base de comparação dele usam a última varredura. O `run` nunca inicia um agente antes de mostrar a decisão. Em um terminal, ele pergunta `Run this?`, e sem terminal precisa do `--yes`: caso contrário, imprime um erro, não inicia nada e sai com o código 3. O prompt é mostrado como o seu comprimento e nunca como texto, e o mesmo vale para todos os outros argumentos, porque uma flag pode conter um segredo (`--api-key sk-...`): só são mostrados o programa, as palavras de subcomando que ele conhece (`exec`, `resume`, `mcp`, ...), a flag de modelo com o seu valor e os nomes das flags, e o resto aparece como `<arg: N chars>`. O agente continua recebendo todos os argumentos sem alteração. O agente inicia com o próprio stdin, stdout e stderr e recebe `AGENTFARE_TIER` e `AGENTFARE_MODEL` no seu ambiente.

Se o comando já seleciona um modelo (`claude --model ...`), essa escolha vence e a escolha do roteador é só uma sugestão. Indicar um modelo diferente com o `--force-model` é um erro de uso. Quando a linha de comando não traz um prompt, como em uma sessão interativa, as regras de prompt são puladas com uma nota, e o `--prompt` ou o `--prompt-file` as adiciona.

| Código de saída | Significado |
|---|---|
| o próprio código do agente | O agente rodou. Uma morte pelo sinal N dá 128 + N |
| 1 | Você respondeu não em `Run this?` |
| 2 | Erro de uso ou de configuração |
| 3 | O stdin não é um terminal e não há `--yes`, então nada foi iniciado |
| 126 | O comando não pode ser executado |
| 127 | O comando não foi encontrado |

</details>

### Agentes personalizados

Qualquer comando pode ser roteado. Adicione-o em `agents:` e dê modelos a ele em `router.run.models`. Os comandos dele são comparados pelo nome base, e `model_flag` é a opção que recebe um modelo:

```yaml
agents:
  aider: {commands: [aider], model_flag: "--model"}
router:
  run:
    models:
      aider: {light: claude-sonnet-5-5, medium: claude-sonnet-5-5, heavy: claude-opus-5-5}
```

```sh
agentfare run --prompt "rename the helper" -- aider
```

O `--model-flag FLAG` nomeia a opção que recebe um modelo em uma única execução, no lugar do `model_flag` da configuração. Só a sintaxe de prompt do Claude Code, do Codex CLI e do Gemini CLI é entendida, então um agente personalizado precisa do `--prompt` ou do `--prompt-file` para que as regras de prompt valham. Sem modelos para o seu nome, ele roda sem alteração e com um aviso. Os logs de agentes personalizados não são lidos pelo ingest, porque a leitura precisa de um parser: o [docs/LOG-FORMATS.md](LOG-FORMATS.md#adding-an-agent) mostra como adicionar um.

### Scripts e CI

`ingest`, `summary`, `sessions`, `models`, `advise`, `report`, `prices` e `run --dry-run` aceitam `--json` (o `report --json` não pode ser combinado com `--format html`). Todo valor é `{"cents": ..., "ucents": ...}`, as participações são pontos-base inteiros, e as chaves são estáveis. A saída que não vai para um terminal não tem códigos de cor, e as notas de andamento vão para o stderr. Os exemplos usam o `jq`, uma ferramenta à parte que talvez você precise instalar.

```sh
agentfare summary --week --json | jq '.total.cents'
agentfare advise --json | jq '.total.saved.cents'
agentfare --no-ingest sessions --all --json > sessions.json   # database as it is

spent=$(agentfare summary --week --json | jq .total.cents)
[ "$spent" -le 5000 ] || { echo "agent spend this week is over \$50" >&2; exit 1; }
```

<details>
<summary>Erros, códigos de saída e opções para scripts</summary>

Problemas de configuração (uma configuração, tabela de preços ou banco de dados ilegível, um ajuste inválido como um `idle_gap_minutes` não numérico, uma data ou um valor de filtro inválido) imprimem uma linha `error: ...` e saem com o código 2, com ou sem `--no-ingest`. Um banco de dados gravado por uma versão mais nova é recusado do mesmo modo. Uma opção desconhecida, ou um valor que o próprio analisador de opções verifica, como `--format pdf`, também sai com 2 e imprime a mensagem de uso do analisador; uma opção global digitada depois do comando, como em `agentfare summary --no-ingest`, recebe como resposta o lugar onde ela vai (`agentfare --no-ingest summary`). `-h` é abreviação de `--help`. O `agentfare prices --refresh` sai com 1 quando nenhum modelo pôde ser conferido.

</details>

| Ajuste | Efeito |
|---|---|
| `--config FILE` ou `AGENTFARE_CONFIG` | Usa este arquivo de configuração em vez de `~/.agentfare/config.yaml` |
| `--home DIR` ou `AGENTFARE_HOME` | Usa este diretório de dados em vez de `~/.agentfare` |
| `AGENTFARE_NOW` | Congela a data de hoje (ISO 8601), para demos e testes |
| `--no-ingest` | Pula a varredura dos logs e usa o banco de dados como está |
