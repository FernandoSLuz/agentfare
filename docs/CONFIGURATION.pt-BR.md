[English](CONFIGURATION.md) | **Português (Brasil)**

# Configuração

## Configuração em 60 segundos

O AgentFare funciona sem arquivo de configuração. Para mudar algo, grave o arquivo com todos os padrões e seus comentários e depois edite-o:

```sh
agentfare config --init   # write ~/.agentfare/config.yaml with every default
agentfare config          # show the files and log folders in use
```

O `agentfare init --write-config` grava o mesmo arquivo. Estes seis ajustes são os que as pessoas mudam primeiro. Cada trecho mostra uma chave como ela deve ficar no arquivo. O arquivo já tem todas essas chaves, então altere as linhas que estão lá e não cole uma segunda cópia: uma chave que aparece duas vezes é um erro que nomeia a chave e a linha (`duplicate key sources at line 86`). Uma chave que você apaga volta ao padrão, então um arquivo só com as chaves que você muda já está completo. Uma chave que não existe (um erro de digitação) gera um aviso que nomeia a chave e diz o que você provavelmente quis dizer.

1. Onde ficam os seus logs, quando um agente os guarda fora da pasta padrão. O valor é uma lista de pastas para aquele agente, e os outros agentes mantêm os padrões:

   ```yaml
   sources:
     claude: [~/work-logs/claude/projects]
   ```

2. O fuso horário que decide a qual dia e a qual semana ISO uma sessão pertence. O padrão é `local`:

   ```yaml
   timezone: America/Toronto
   ```

3. O intervalo de inatividade. Uma pausa mais longa que isso não conta como tempo ativo da sessão. Mudá-lo faz a próxima execução ler todos os logs de novo:

   ```yaml
   idle_gap_minutes: 15
   ```

4. Com o que o `advise` compara e quanta certeza ele precisa ter. Este exemplo compara as sessões leves e médias com o `claude-sonnet-5-5`, mantém as pesadas, só recomenda uma troca quando ela é pelo menos duas vezes mais barata e só lista uma sessão em linha própria acima de 25 centavos:

   ```yaml
   router:
     recommend: {light: claude-sonnet-5-5, medium: claude-sonnet-5-5, heavy: null}
     min_saving_ratio: 2
     advise: {min_cost_cents: 25}
   ```

   O modelo recomendado precisa estar na tabela de preços com um preço verificado. Os limites dos sinais e os cortes dos níveis também ficam em `router` (veja [Como o roteador decide](#como-o-roteador-decide)).

5. Preços. Um arquivo em `~/.agentfare/pricing.yaml` substitui a tabela embutida, e o `pricing_file` aponta para outro caminho:

   ```yaml
   pricing_file: ~/prices/my-prices.yaml
   ```

   [Substituindo preços](PRICES.pt-BR.md#substituindo-preços) mostra como começar de uma cópia da tabela embutida.

6. Os agentes que o `agentfare run` conhece. Adicione um comando em `agents:` e dê a ele um modelo para cada nível:

   ```yaml
   agents:
     aider: {commands: [aider], model_flag: "--model"}
   router:
     run:
       models:
         aider: {light: claude-sonnet-5-5, medium: claude-sonnet-5-5, heavy: claude-opus-5-5}
   ```

[Todas as chaves de configuração](#todas-as-chaves-de-configuração) lista o resto, com o padrão de cada uma e o que ela faz.

## Como o roteador decide

O roteador não tem modelo de IA nem aprendizado. São alguns limites em `router:` no `config.yaml`, aritmética de inteiros e uma linha de explicação por decisão, e ele lê contadores e comprimentos, nunca texto. Esta seção traz todas as regras e todos os padrões. O [docs/ROUTING.md](ROUTING.md) tem as tabelas completas e a história de como os padrões foram calibrados.

### `advise`: olhando para trás

Cada sessão recebe uma pontuação de 0 a 10 em cinco sinais que os parsers já extraem: tokens de entrada, chamadas de ferramentas, arquivos tocados, repetições por erro e minutos ativos. A pontuação escolhe um nível (leve, médio ou pesado), e uma sessão leve ou média é recalculada em um modelo mais barato. Uma troca só é recomendada quando ela é pelo menos 1,2 vez mais barata.

<details>
<summary>Sinais, limites e níveis</summary>

Cada sessão é medida em cinco sinais que os parsers já extraem. Um sinal vale 0 ponto abaixo do limite `medium`, 1 ponto a partir de `medium` e 2 pontos a partir de `heavy` (a comparação é `>=`), então uma sessão pontua de 0 a 10:

<!-- generated: signals -->

| Signal | What it counts | 1 point from | 2 points from |
|---|---|---|---|
| `router.signals.input_tokens` | Every input token of the session, all models added up: uncached, cache reads and cache writes. Output tokens are left out. | 2,000,000 | 25,000,000 |
| `router.signals.tool_calls` | Tool invocations: reading, searching, editing and running commands. | 25 | 180 |
| `router.signals.files_touched` | Distinct files written or edited. A count, never names. | 1 | 6 |
| `router.signals.error_retries` | Tool calls that came back as an error. | 2 | 8 |
| `router.signals.active_minutes` | Active seconds divided by 60. Pauses longer than `idle_gap_minutes` do not count. | 10 | 80 |

<!-- /generated -->

A pontuação escolhe um nível:

<!-- generated: tiers -->

| Score | Tier |
|---|---|
| 0 to 2 | light |
| 3 to 6 | medium |
| 7 to 10 | heavy |

The cuts are `router.tiers`: `light_max: 2` and `medium_max: 6`.

<!-- /generated -->

Todo sinal conta igual. Para fazer um deles pesar menos, aumente os limites dele, e para desligá-lo ponha os dois acima de qualquer coisa que você vá ver. Não há pesos para ajustar. Os padrões são os tercis arredondados de 470 sessões reais com prompts de uma máquina (Claude Code e Codex CLI), então cerca de um terço das sessões cai em cada faixa de pontuação por sinal.

</details>

<details>
<summary>A regra de recomendação, o que o advise lista e um exemplo calculado</summary>

O `router.recommend` mapeia cada nível ao modelo de comparação: `gpt-6.1-sol` para `light` e `medium`, e `null` para `heavy`, que mantém o que você usou. O uso completo da sessão, todos os modelos somados, é recalculado nesse modelo balde por balde, com as taxas próprias dele. Uma troca só é recomendada quando o novo custo é pelo menos `router.min_saving_ratio` (1.2) vez menor. A comparação usa inteiros exatos, então uma sessão que é exatamente 1,2 vez mais barata se qualifica. Uma sessão que não se qualifica recebe uma nota que diz por quê, como `already cheaper than gpt-6.1-sol`, `heavy: keep` ou `gpt-6.1-sol is only 1.1x cheaper (minimum 1.2x)`.

Por padrão, o `advise` lista no máximo 15 sessões (`--limit`), a de maior economia primeiro, e só sessões com pelo menos um prompt que custaram pelo menos 10 centavos (`router.advise.min_cost_cents`). Todo o resto, em sua maioria threads de subagente e de revisão automática que ninguém iniciou, entra nos totais e é dobrado em uma linha de resumo por grupo. O `--all` as lista. A tabela semanal conta só as sessões com preço completo, e cada linha dela usa uma única precisão (quatro casas decimais nos três valores assim que um deles não for um centavo inteiro), de modo que as colunas fecham na tela. Sob a tabela, uma linha divide a economia entre as sessões que você iniciou e as threads de subagente ou de segundo plano, e o `report` cita a mesma divisão.

O nível e a decisão de trocar pertencem à sessão inteira, tomados sobre os tokens dela ao longo de toda a vida, mas o dinheiro segue o relógio (veja [O dinheiro é atribuído a quando foi gasto](HOW-IT-WORKS.pt-BR.md#o-dinheiro-é-atribuído-a-quando-foi-gasto)): com o `--week`, uma sessão que começou na semana anterior é pontuada e julgada pelo uso completo e mostrada com a parte que gastou dentro da semana. É por isso que as linhas semanais somam as linhas de um período mais longo. Uma fatia de uma sessão que rodou em um modelo mais barato que o recomendado pode mostrar uma economia abaixo de zero, e a linha dela então diz `not cheaper for the part inside this period`. Uma sessão que atravessa duas semanas aparece nas duas linhas semanais e uma vez na linha de Total. Cada janela é recalculada por conta própria, então um modelo recomendado cujo preço é uma fração de microcentavo por token pode diferir de recalcular a sessão inteira de uma vez em no máximo meio microcentavo por janela, o que nunca aparece na precisão de centavos.

O `advise` compara preços, não o que o seu agente consegue rodar. Quando o modelo recomendado pertence a outro provedor que não o da sessão, a linha de detalhe diz isso, e o `--json` traz `"other_provider": true`.

#### Exemplo calculado

A sessão do Codex dos logs de exemplo, pontuada com os padrões:

<!-- generated: worked -->

| Signal | Value | medium | heavy | Points |
|---|---|---|---|---|
| `input_tokens` | 100,000 | 2,000,000 | 25,000,000 | 0 |
| `tool_calls` | 5 | 25 | 180 | 0 |
| `files_touched` | 2 | 1 | 6 | 1 |
| `error_retries` | 1 | 2 | 8 | 0 |
| `active_minutes` | 10.0 | 10 | 80 | 1 |
| Score |  |  |  | 2 of 10 (light) |

<!-- /generated -->

Uma pontuação 2 é `light`, então a sessão é recalculada no `gpt-6.1-sol`. Os preços são por milhão de tokens, então cada produto é dividido por 1.000.000:

```
gpt-6-astra   40,000 x $10 + 60,000 x $1    + 6,000 x $50 = $0.40 + $0.06  + $0.30 = $0.76
gpt-6.1-sol   40,000 x $2  + 60,000 x $0.10 + 6,000 x $10 = $0.08 + $0.006 + $0.06 = $0.146
$0.76 / $0.146 = 5.2x, which is above the 1.2x minimum, so the switch is advised
```

A sessão do Gemini fica como está. Ela custou $0.22 no `gemini-2.5-pro` e custaria $0.287 no `gpt-6.1-sol`, então nada é recomendado. A sessão do Claude Code pontua 7 (pesada) e é mantida.

</details>

### `run`: olhando para a frente

O `run` pontua uma tarefa a partir do que consegue ver antes de qualquer coisa acontecer: o comprimento do prompt, o número de arquivos do repositório e três famílias de palavras-chave. Cada regra que dispara acrescenta uma linha ao painel de decisão. Ele nunca lê os seus logs e nunca cria o banco de dados.

<details>
<summary>Regras do run, correspondência de palavras-chave, a base de comparação e uma escolha pesada</summary>

O `run` nunca varre os seus logs e nunca cria o banco de dados: ele abre o existente somente para leitura, para o histórico por trás da estimativa, então a decisão aparece na hora, mesmo na primeira execução. Sem banco de dados (ou com um vazio), ele usa os orçamentos de tokens padrão e acrescenta o aviso `no usage history yet (run agentfare ingest to personalize estimates)`.

<!-- generated: run-rules -->

| Rule | Points | Default | Config key |
|---|---|---|---|
| Prompt length in characters | +1 from `medium`, +2 from `heavy` | 400 / 1,500 | `router.run.prompt_chars` |
| Files in the repository | +1 from `medium`, +2 from `heavy` | 200 / 1,200 | `router.run.repo_files` |
| Heavy keywords | +2 for the first distinct keyword, +1 for each further one, at most 2 more | refactor, architect, migrat, redesign, rewrit, overhaul, security, concurrency, refator, arquitet, migr, reescrev, reescrit, seguranc, concorrenc | `router.run.heavy_keywords` |
| Light keywords | The same, subtracted | typo, renam, docstring, comment, format, lint, bump, readme, changelog, renomear, renome, comentar, comentario, formatar, erro de digitacao | `router.run.light_keywords` |
| Medium keywords | +1 once, however many of them match | implement, feature, debug, bug, fix, test, optimi, perform, investigat, design, integrat, endpoint, api, schema, upgrade, funcionalidade, depur, teste, otimiz, desempenho, investig, projeto, integr, corrig | `router.run.medium_keywords` |

| Score | Tier |
|---|---|
| 0 | light |
| 1 to 2 | medium |
| 3 and up | heavy |

The cuts are `router.run.tiers`: `light_max: 0` and `medium_max: 2`.

<!-- /generated -->

As palavras-chave casam com o início de uma palavra, em qualquer caixa e com ou sem acentos. `refactor` encontra `refactoring` e `Refactored`, e `format` não encontra `information`. Um verbo que muda de terminação é listado como radical, então `migrat` encontra `migrate`, `migrating` e `migration`. Os padrões trazem radicais em inglês e em português (`migr` encontra `migrar`). Um radical em português é escrito sem acentos e longo o bastante para deixar outras palavras em paz: `seguranc` encontra `segurança`, `projeto` encontra `projetos` e `corrig` encontra `corrigir`. Palavras-chave que começam a mesma palavra contam uma vez. O prefixo é grosseiro de propósito: `comment` também casa com `commentary`, então escreva um radical mais longo quando isso importar. Uma palavra-chave conta uma vez, não importa quantas das formas dela apareçam. As famílias pesada e leve pontuam a primeira palavra-chave com `router.run.keyword_points` e cada uma a mais com 1 ponto a mais, até 2 a mais. A família média (trabalho comum de funcionalidade e de bug: `implement`, `fix`, `test`, `api`, ...) soma 1 uma vez, não importa quantas das palavras-chave dela apareçam. Se houver palavras de várias famílias, os pontos se somam, e o total nunca fica abaixo de 0. `router.run.keyword_points: 0` desliga as famílias de palavras-chave. Só as palavras da sua configuração são impressas, nunca texto do prompt.

O repositório é o diretório em que você inicia o `agentfare run`. A contagem para no limite `heavy` (mostrado como `1200+`), pula `.git`, `node_modules`, `.venv`, `build`, `dist`, `target`, `__pycache__` e os caches de ferramentas usuais, não segue links simbólicos e nunca abre um arquivo.

Com os cortes padrão, um motivo basta para `medium`, e `heavy` exige um terceiro ponto, o que significa um segundo motivo além de uma palavra-chave pesada ou de um tamanho grande:

| O que disparou | Pontuação | Nível |
|---|---|---|
| Nada, ou palavras-chave leves que cancelam o que disparou | 0 | light |
| Uma palavra-chave média, uma regra de tamanho em `medium` (+1), uma palavra-chave pesada, ou uma regra de tamanho em `heavy` (+2), ou dois motivos de +1 | 1 ou 2 | medium |
| Duas palavras-chave pesadas (+2 +1), uma palavra-chave pesada com uma média ou com qualquer regra de tamanho, ou uma regra de tamanho `heavy` com uma `medium` | 3 ou mais | heavy |

O nível escolhe o modelo por meio de `router.run.models`. Por padrão, o Claude Code roda `claude-sonnet-5-5` nas tarefas leves e médias e `claude-opus-5-5` nas pesadas, o Codex CLI roda `gpt-6.1-sol` e `gpt-6-astra`, e o Gemini CLI roda `gemini-3.1-flash-lite`, `gemini-3-flash-preview` e `gemini-3.1-pro-preview`. O painel calcula o preço de um orçamento de tokens no modelo escolhido e, ao lado, na base de comparação, que é o que você teria rodado sem o roteador. A base de comparação é o modelo com mais gasto daquele agente nos últimos 30 dias do seu histórico, contados para trás a partir do gasto mais recente no banco de dados e não a partir do relógio, de modo que o mesmo banco de dados sempre dá a mesma resposta. Sem gasto com preço nessa janela, é o modelo com mais gasto no geral, e sem nenhum histórico com preço, é o modelo do nível pesado do agente. O painel nomeia qual foi usado e, no caso do recente, o dia em que a janela começa (`your most used claude model in the last 30 days, since 2026-08-31`). Quando a escolha é a base de comparação (um alias conta como o modelo que ele representa), não há linha de economia, porque não há nada a economizar, e quando um modelo diferente custa o mesmo ou mais, a linha diz isso em vez de mostrar uma economia. O orçamento é a mediana das suas próprias sessões passadas do mesmo agente e nível quando há 5 delas que uma pessoa iniciou, e `router.run.default_tokens` até então. O painel diz qual foi usado.

O Claude Code também aceita nomes curtos de modelo (`--model opus`) que não estão na tabela de preços. O `router.run.model_aliases` diz qual modelo cada um representa, para que a estimativa possa calcular o preço (`opus` é `claude-opus-5-5` por padrão); o painel mostra `opus (alias for claude-opus-5-5)` e o comando mantém o alias que você escreveu. O `agentfare run --dry-run --json` imprime a decisão como um único objeto JSON para scripts: o nível, a pontuação, os motivos, o modelo, a estimativa e a base de comparação como `{cents, ucents}`, `baseline_model`, `baseline_basis` (`recent`, `all_time` ou `configured`), `baseline_since` (o primeiro dia da janela de 30 dias, para `recent`) e o comando com o prompt trocado pelo seu comprimento.

Uma escolha pesada, a partir da configuração de exemplo depois de as sessões de exemplo terem sido lidas (o `run` começa do mesmo diretório pequeno, então a regra do repositório não dispara):

<!-- run: agentfare run --dry-run -- claude -p "refactor the billing module and migrate it to the new API" -->
```
╭─ agentfare run (dry run) ────────────────────────────────────────────────────────────────────────╮
│ agent     claude                                                                                 │
│ prompt    57 chars, from the command line                                                        │
│ tier      heavy (score 4)                                                                        │
│           - heavy keywords refactor, migrat: +3                                                  │
│           - medium keyword api: +1                                                               │
│ model     claude-opus-5-5 (router pick)                                                          │
│ estimate  ~$43.78 on claude-opus-5-5, typical heavy task (no history yet)                        │
│ baseline  ~$43.78 on claude-opus-5-5 (your most used claude model in the last 30 days, since     │
│           2026-08-31)                                                                            │
│ command   claude --model claude-opus-5-5 -p '<prompt: 57 chars>'                                 │
╰──────────────────────────────────────────────────────────────────────────────────────────────────╯
```

</details>

### Todas as chaves de configuração

<details>
<summary>Todas as chaves com seus padrões e o que elas fazem</summary>

O `agentfare config --init` grava o `~/.agentfare/config.yaml` com estes padrões e comentários explicativos. Ele se recusa a sobrescrever um arquivo existente, a menos que você acrescente `--force`, que substitui até um arquivo que não é um YAML válido, e grava no arquivo nomeado com `--config` quando você dá um. O `agentfare config --default` imprime os padrões embutidos, e o `agentfare config` puro mostra os arquivos e os diretórios de log em uso.

Uma chave que você apaga volta ao padrão. Um valor inválido interrompe o comando com uma linha `error: ...` que nomeia a chave ou o valor, e código de saída 2, e o mesmo vale para um `pricing_file` que não existe (deixe-o `null` para usar a tabela embutida). Uma chave que não existe, em geral um erro de digitação, não é um erro. É um aviso no stderr que nomeia o arquivo e diz o que você provavelmente quis dizer, de modo que um limite com o nome errado nunca é ignorado em silêncio: `warning: /home/dev/.agentfare/config.yaml: unknown key router.min_saving_ratioo (did you mean min_saving_ratio?)`. O arquivo é nomeado como você o deu com `--config` ou `AGENTFARE_CONFIG`, senão pelo caminho em que foi encontrado, senão `built-in config`. Um modelo para o qual você aponta `router.recommend` ou `router.run.models` e que não tem preço verificado na tabela de preços gera um aviso do mesmo jeito.

O `timezone: local` segue o fuso da máquina com as regras de horário de verão dele, a partir de `TZ` (um nome como `America/Toronto` ou uma regra POSIX como `EST5EDT,M3.2.0,M11.1.0`) ou de `/etc/localtime`. Quando ele não pode ser lido como um fuso nomeado com regras de horário de verão, um aviso no stderr diz isso e sugere um nome IANA. Os caminhos relativos no arquivo são resolvidos a partir do diretório que o contém.

<!-- generated: config -->

| Key | Default | Meaning |
|---|---|---|
| `timezone` | `local` | Time zone that decides which day and ISO week a session belongs to: `local`, `UTC` or an IANA name such as `America/Toronto`. |
| `idle_gap_minutes` | `30` | A pause longer than this does not count as active session time. Changing it re-reads the logs automatically. |
| `database` | `~/.agentfare/agentfare.db` | The SQLite file. The default follows `AGENTFARE_HOME` and `--home`. |
| `pricing_file` | `null` | Price table override. `null` means `~/.agentfare/pricing.yaml` when it exists, otherwise the built-in table. A path that does not exist is an error. |
| `sources` | `{claude: [~/.claude/projects], codex: [~/.codex/sessions, ~/.codex/archived_sessions], gemini: [~/.gemini/tmp], pi: [~/.pi/agent/sessions]}` | Directories scanned recursively for each agent's session logs. The second Codex directory holds threads archived in the app. An agent left at its default follows `CLAUDE_CONFIG_DIR`, `CODEX_HOME`, `GEMINI_CLI_HOME` and `PI_CODING_AGENT_DIR`. |
| `router.signals.input_tokens` | `{medium: 2000000, heavy: 25000000}` | Points for the total input tokens of a session (see the signals table above). |
| `router.signals.tool_calls` | `{medium: 25, heavy: 180}` | Points for the number of tool calls. |
| `router.signals.files_touched` | `{medium: 1, heavy: 6}` | Points for the number of distinct files written or edited. |
| `router.signals.error_retries` | `{medium: 2, heavy: 8}` | Points for the number of tool calls that returned an error. |
| `router.signals.active_minutes` | `{medium: 10, heavy: 80}` | Points for the active minutes of a session. |
| `router.tiers` | `{light_max: 2, medium_max: 6}` | Total score (0 to 10) to tier: `light` up to `light_max`, `medium` up to `medium_max`, `heavy` above. |
| `router.recommend` | `{light: gpt-6.1-sol, medium: gpt-6.1-sol, heavy: null}` | Model `advise` compares each tier against. `null` keeps the model you used. |
| `router.min_saving_ratio` | `1.2` | A switch is advised only when it is at least this many times cheaper. At least 1. |
| `router.advise.min_cost_cents` | `10` | A session with prompts gets its own line in `advise` only when it cost at least this many cents. The rest are summed on one line each. |
| `router.run.tiers` | `{light_max: 0, medium_max: 2}` | Score of a `run` pick (0 to 9 with the defaults) to tier, like `router.tiers`. |
| `router.run.prompt_chars` | `{medium: 400, heavy: 1500}` | Prompt length that adds 1 point (`medium`) and 2 points (`heavy`). |
| `router.run.repo_files` | `{medium: 200, heavy: 1200}` | File count of the repository that adds 1 point (`medium`) and 2 points (`heavy`). |
| `router.run.heavy_keywords` | `[refactor, architect, migrat, redesign, rewrit, overhaul, security, concurrency, refator, arquitet, migr, reescrev, reescrit, seguranc, concorrenc]` | Word stems that add points. A stem matches every word that starts with it. |
| `router.run.light_keywords` | `[typo, renam, docstring, comment, format, lint, bump, readme, changelog, renomear, renome, comentar, comentario, formatar, erro de digitacao]` | Word stems that subtract points, matched the same way. |
| `router.run.medium_keywords` | `[implement, feature, debug, bug, fix, test, optimi, perform, investigat, design, integrat, endpoint, api, schema, upgrade, funcionalidade, depur, teste, otimiz, desempenho, investig, projeto, integr, corrig]` | Word stems of ordinary feature and bug work: they add 1 point, once, however many of them match. |
| `router.run.keyword_points` | `2` | Points for the first matching keyword of a heavy or light family. `0` turns the keyword families off. |
| `router.run.model_aliases` | `{opus: claude-opus-5-5, sonnet: claude-sonnet-5-5, haiku: claude-haiku-4-5, fable: claude-fable-5-1}` | Short model names an agent CLI accepts (`--model opus`) that are not in the price table: the estimate prices an alias as the model named here. Your entries are merged over these. |
| `router.run.models.claude` | `{light: claude-sonnet-5-5, medium: claude-sonnet-5-5, heavy: claude-opus-5-5}` | Model `run` picks for Claude Code, per tier. |
| `router.run.models.codex` | `{light: gpt-6.1-sol, medium: gpt-6.1-sol, heavy: gpt-6-astra}` | Model `run` picks for Codex CLI, per tier. |
| `router.run.models.gemini` | `{light: gemini-3.1-flash-lite, medium: gemini-3-flash-preview, heavy: gemini-3.1-pro-preview}` | Model `run` picks for Gemini CLI, per tier. |
| `router.run.default_tokens.light` | `{input: 30000, cache_read: 600000, cache_write: 25000, output: 7000}` | Token budget behind the cost estimate of a light task, until there are 5 past sessions of the same agent and tier. |
| `router.run.default_tokens.medium` | `{input: 135000, cache_read: 8800000, cache_write: 130000, output: 65000}` | The same for a medium task. |
| `router.run.default_tokens.heavy` | `{input: 770000, cache_read: 118000000, cache_write: 1500000, output: 480000}` | The same for a heavy task. |
| `local` | `{providers: [local, ollama, lmstudio, llama-swap, vllm], reference_model: null, power_watts: null, kwh_usd: null, amortization_usd_per_hour: null}` | Settings for `agentfare local`: provider names counted as local, optional reference paid model, power draw, electricity rate and hourly hardware amortization. |
| `agents.claude` | `{commands: [claude], model_flag: --model}` | Commands that count as Claude Code (matched by basename) and the flag that takes a model. |
| `agents.codex` | `{commands: [codex], model_flag: --model}` | Commands that count as Codex CLI, and its model flag. |
| `agents.gemini` | `{commands: [gemini], model_flag: --model}` | Commands that count as Gemini CLI, and its model flag. |

<!-- /generated -->

</details>

### O que o roteador não mede

A estimativa recalcula as mesmas contagens de tokens em outro modelo. Ela não sabe se esse modelo teria precisado de mais turnos, mais tentativas ou mais raciocínio para fazer o mesmo trabalho, os tokenizadores diferem entre fornecedores, e um modelo mais barato pode usar o cache de outro jeito. A qualidade das respostas não é medida de modo algum. `light` descreve o tamanho de uma sessão, e uma mudança de uma linha em um bug sutil pontua leve em todos os sinais e continua sendo difícil. A unidade é a sessão, então uma sessão que resolveu cinco tarefas parece pesada e cinco sessões curtas parecem leves. O `run` é um palpite sobre uma tarefa que ninguém rodou ainda, e as regras dele são visíveis para que você possa contrariá-las.

### Ajustes

<details>
<summary>Olhe primeiro a sua própria distribuição e só depois mude um limite</summary>

Olhe a sua própria distribuição antes de mudar um limite (isto precisa do `jq`):

```sh
# how many sessions of each tier, among those you prompted
agentfare advise --all --json | jq '[.sessions[] | select(.prompts > 0) | .tier] | group_by(.) | map({(.[0]): length}) | add'

# your own terciles of one signal, here tool_calls
agentfare advise --all --json | jq '[.sessions[] | select(.prompts > 0) | .signals.tool_calls] | sort | [.[length/3|floor], .[length*2/3|floor]]'
```

Depois edite o `~/.agentfare/config.yaml`:

- Sessões demais saem pesadas, ou de menos: mova os limites de `router.signals` para os seus próprios tercis, ou mova `router.tiers`. Aumentar o `medium_max` em um ponto move para média as sessões que pontuam exatamente esse valor, que antes eram pesadas.
- Você quer sugestões menos numerosas e mais seguras: aumente `router.min_saving_ratio` (`2` só recomenda trocas que cortam o custo pela metade) ou ponha `router.recommend.medium` em `null`, para que só as sessões leves sejam comparadas.
- Você usa um único fornecedor: aponte `router.recommend` para o modelo mais barato desse fornecedor, por exemplo `{light: claude-sonnet-5-5, medium: claude-sonnet-5-5, heavy: null}`. O modelo precisa estar na tabela de preços com um preço verificado.
- A lista ainda tem ruído: aumente `router.advise.min_cost_cents`.
- Um sinal engana você: ponha os dois limites dele muito acima de qualquer coisa que você vá ver.
- O `run` escolhe pesado com frequência demais: ponha `router.run.tiers.medium_max` em 3, e o pesado passa a precisar de 4 pontos. Com frequência de menos: diminua `router.run.prompt_chars` e `router.run.repo_files`, ou acrescente palavras-chave nas palavras que você escreve, por exemplo `refator` cobre `refatorar` e `refatoração`.

O `agentfare advise --all` mostra a pontuação e a explicação de uma linha de cada sessão depois de cada mudança.

</details>
