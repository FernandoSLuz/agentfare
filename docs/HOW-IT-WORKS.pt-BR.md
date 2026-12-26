[English](HOW-IT-WORKS.md) | **Português (Brasil)**

# Como funciona

![Diagrama: os logs de sessão do Claude Code, do Codex CLI e do Gemini CLI são lidos por um parser por agente para um banco SQLite local de contagens de tokens, precificados com uma tabela YAML e exibidos por summary, advise, run e report. Tudo fica na sua máquina.](images/how-it-works.png)

[O mesmo diagrama em SVG](images/how-it-works.svg). Cada parser lê um arquivo de log linha por linha, ignora as linhas que não consegue ler e os tipos de registro que não conhece, remove as respostas que o agente registrou duas vezes e devolve um registro por sessão, com os tokens de cada resposta sob o horário dessa resposta. O [docs/ARCHITECTURE.md](ARCHITECTURE.md) tem o mapa de módulos e as invariantes, e o [docs/LOG-FORMATS.md](LOG-FORMATS.md) documenta cada formato de log.

## Privacidade

* O AgentFare guarda ids, nomes de projeto, horários, contagens de chamadas de ferramentas, de arquivos e de prompts, e contagens de tokens por modelo e por janela de 15 minutos.
* Ele nunca guarda, imprime nem inclui em relatórios prompts, respostas, entradas ou saídas de ferramentas, nem conteúdo de arquivos. Os testes dos parsers plantam uma sequência marcadora em todo campo de conteúdo dos logs de exemplo e falham se ela chegar a um registro de sessão, e o `tests/test_e2e_fixtures.py` procura essa sequência nos bytes brutos do diretório de dados depois de um ingest.
* Ele não abre nenhuma conexão de rede, exceto no `agentfare prices --refresh`. O `tests/test_no_network.py` garante isso com uma varredura do código-fonte e uma proteção em tempo de execução que bloqueia sockets enquanto todos os outros comandos rodam.
* Tudo o que ele cria é privado para você: diretórios novos são `0700` e arquivos novos são `0600`.
* Os relatórios escondem os nomes de projeto, a menos que você passe `--show-projects`, porque relatórios costumam ser publicados.

<details>
<summary>O que é guardado: as três tabelas, os caminhos de arquivo e as permissões</summary>

O banco de dados é um arquivo SQLite simples, com três tabelas:

| Tabela | Colunas |
|---|---|
| `sessions`, uma linha por sessão | `key`, `agent`, `session_id`, `project`, `started_at`, `ended_at`, `wall_seconds`, `active_seconds`, `tool_calls`, `files_touched`, `error_retries`, `turns`, `prompts`, `primary_model`, `source_path`, `ingested_at` |
| `session_usage`, uma linha por sessão, modelo e janela de 15 minutos | `key`, `model`, `slot`, `input`, `cache_read`, `cache_write`, `cache_write_1h`, `output`, `provider`, `duration_ms` |
| `ingested_files`, para que logs sem mudança não sejam lidos de novo | `path`, `agent`, `signature`, `sessions` |

Prompts, respostas, entradas e saídas de ferramentas e conteúdo de arquivos nunca são copiados para um registro. `tool_calls`, `files_touched`, `error_retries`, `turns` e `prompts` são contagens, e `project` é o nome de um repositório ou diretório, nunca um caminho completo. Os testes dos parsers plantam uma sequência marcadora em todo campo de conteúdo dos logs de exemplo e garantem que ela nunca chega a um registro de sessão, e o `tests/test_e2e_fixtures.py` procura essa sequência nos bytes brutos do diretório de dados depois de um ingest.

`source_path` e `ingested_files.path` são os caminhos dos arquivos de log. No Claude Code, o nome da pasta nesse caminho é o diretório de trabalho codificado do projeto, então o banco de dados contém, sim, os nomes dos diretórios dos seus projetos. Os relatórios escondem os nomes de projeto, a menos que você passe `--show-projects`.

O diretório de dados é `~/.agentfare` (use `AGENTFARE_HOME` ou `--home` para movê-lo). O esquema do banco de dados tem versão em `PRAGMA user_version` (atualmente 4) e é atualizado no próprio lugar: um banco de uma versão mais antiga é reconstruído quando o próximo comando o abre, suas linhas antigas vão para a janela em que a sessão começou, e os logs são lidos de novo (o `ingested_files` é esvaziado) para que cada resposta caia na sua própria janela. Um banco gravado por uma versão mais nova é recusado com um erro e deixado como está, e um que não pode ser lido gera uma mensagem de erro com uma dica: apague o arquivo e a próxima execução o reconstrói a partir dos logs que ainda existirem.

O que o AgentFare cria é privado para você, seja qual for o seu `umask`: um diretório de dados novo é `0700` e um banco novo é `0600` (assim como os arquivos `-journal` e `-wal` dele), o `config --init` e um `pricing.yaml` novo gerado por `prices --refresh --write` são `0600`, e todo arquivo que o `report` grava também. Um diretório ou arquivo que já existe mantém a permissão que tem. Os arquivos são substituídos por meio de um arquivo temporário novo, e o nome padrão do relatório (`agentfare-report-<semana>.html`) é criado sem seguir um link simbólico plantado ali, de modo que um link não consegue redirecionar uma escrita. Um arquivo de configuração ou de preços cujos aliases YAML se expandem para mais de 100.000 valores é recusado com um erro em vez de ser carregado, e caracteres de controle ou sobreposições bidirecionais em um nome vindo de um log, de uma resposta de servidor ou de uma mensagem de erro aparecem como `?`. Um pipe nomeado entre os logs é ignorado, então uma varredura nunca trava nele. Um nome de projeto, id de sessão ou id de modelo vindo de um log é guardado com no máximo 200 caracteres (um nome mais longo mantém o início e termina em `...` e oito dígitos hexadecimais). Um arquivo de configuração ou de preços só é lido quando é um arquivo regular de no máximo 10 MB, e um `--prompt-file` de no máximo 2 MB, então `/dev/zero` ou um pipe nomeado termina em uma linha `error:` em vez de travar. Uma chave escrita duas vezes em um mapeamento de um arquivo de configuração ou de preços é um erro que nomeia a chave e a linha (`duplicate key input at line 5`).

</details>

<details>
<summary>Nenhuma rede, exceto um comando</summary>

Só o `agentfare prices --refresh` abre uma conexão. O `tests/test_no_network.py` garante isso de duas formas. Uma varredura estática falha quando qualquer módulo que não seja o `pricefetch.py` importa um módulo capaz de usar a rede ou esconde uma importação, e uma proteção em tempo de execução bloqueia sockets e a criação de processos enquanto todos os outros comandos rodam sobre os dados de exemplo. O `--refresh` nunca edita um preço: ele informa o que as páginas oficiais mostram e deixa a decisão com você.

</details>

## O dinheiro é atribuído a quando foi gasto

<details>
<summary>Como uma sessão que atravessa a meia-noite ou o limite de uma semana é dividida</summary>

Uma sessão pode durar horas ou dias, atravessando a meia-noite ou o limite de uma semana. O AgentFare não lança tudo no dia em que a sessão começou. Cada resposta tem o seu próprio horário, e os tokens dela vão para a janela UTC de 15 minutos em que esse horário cai (`2026-09-28T09:45:00Z` cobre de 09:45:00 a 09:59:59). Um dia ou uma semana ISO é então a soma das janelas dentro dele, convertida para o seu `timezone`. É por isso que `summary`, `sessions`, `models`, `advise` e `report` concordam para o mesmo período: um total é o dinheiro gasto dentro do período, não importa em que dia as sessões começaram. Cada janela é cobrada ao que o modelo custava no dia dela (UTC), então um preço que mudou não altera o custo das sessões anteriores a ele ([Um preço que mudou](PRICES.pt-BR.md#um-preço-que-mudou)).

Uma sessão que atravessa a borda de um período entra nesse período só com a sua parte. Ela conta como uma sessão ali (na coluna `Sess` do `summary`, na lista do `sessions`, na tabela semanal) e como uma sessão em um total que cobre os dois lados. Seus contadores (prompts, chamadas de ferramentas, arquivos tocados, tempo ativo) e a sua pontuação de complexidade continuam sendo da sessão inteira, porque descrevem a sessão, não o período. O `sessions` marca essa sessão com `*` e com `"clipped": true` no `--json`; o `advise` pontua a sessão pelo uso total dela e coloca em cada semana a parte do dinheiro que é dela. Uma resposta cujo registro não tem horário utilizável conta no horário em que a sessão começou.

</details>

## O dinheiro é um inteiro

<details>
<summary>Microcentavos, os cinco baldes de tokens e uma conta de exemplo</summary>

Todos os valores são microcentavos inteiros, em que um centavo equivale a 1.000.000 de microcentavos. Um preço é um número decimal de dólares por milhão de tokens, o custo de uma sessão é a soma, sobre cinco baldes de tokens, de tokens vezes preço, calculada com decimais exatos e arredondada para cima (metade para cima) uma única vez, e todo total é uma soma de inteiros, então números de ponto flutuante nunca tocam em um valor. A exibição mostra centavos inteiros a partir de US$ 1 (`$4.20`) e, abaixo de US$ 1, mostra duas casas decimais quando o valor é um centavo inteiro e quatro quando não é (`$0.0592`). O `--json` imprime cada valor como `{"cents": ..., "ucents": ...}`.

Cada parser mapeia os contadores do seu agente para os mesmos cinco baldes, de modo que o cálculo de preço nunca conta nada em dobro:

| Balde | O que guarda | Precificado em |
|---|---|---|
| `input` | Tokens de entrada sem cache | `input` |
| `cache_read` | Entrada servida pelo cache do prompt | `cached_input` (o preço de entrada quando a tabela não tem esse) |
| `cache_write` | Escritas no cache com a duração padrão de 5 minutos | `cache_write` (o preço de entrada quando a tabela não tem esse) |
| `cache_write_1h` | Escritas no cache com duração de 1 hora, que só o Claude Code registra | `cache_write_1h` (depois `cache_write`, depois `input`) |
| `output` | Tokens de saída, incluindo os tokens de raciocínio e de pensamento | `output` |

Para a sessão do Codex nos logs de exemplo (40.000 tokens de entrada sem cache, 60.000 em cache e 6.000 de saída no `gpt-6-astra`, a $10, $1 e $50 por milhão):

```
40,000 x $10 + 60,000 x $1 + 6,000 x $50 = $0.40 + $0.06 + $0.30 = $0.76 = 76,000,000 micro-cents
```

</details>

## Preços não verificados

Um preço que a página do provedor não confirmou aparece como a palavra `unverified` na tabela de preços. Um modelo cujo preço de entrada ou de saída é `unverified`, ou que nem está na tabela, fica fora de todo total em dólar: o total ganha um `+` no fim (por exemplo `$3.41+`), a célula de custo do modelo diz `unverified` (`unknown` quando o modelo não está na tabela), e um bloco `warning:` nomeia o modelo e quantos tokens não foram contados. Um modelo com preço de entrada e de saída verificados, mas com preço de entrada em cache ou de escrita em cache não verificado, ainda é contado, com esses tokens cobrados a uma taxa de reserva (o preço de entrada), e o aviso diz isso. O `advise` vai um passo além e não dá nenhum conselho sobre uma sessão que tenha qualquer uso sem preço, porque uma porcentagem economizada sobre metade de uma sessão não significaria nada. O `agentfare prices --unverified` lista as linhas afetadas.
