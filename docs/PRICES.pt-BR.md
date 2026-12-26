[English](PRICES.md) | **Português (Brasil)**

# Preços

## Fontes de preços

Todos os preços foram lidos na página de preços ou do modelo do próprio provedor, em dólares americanos por milhão de tokens, na data da coluna Checked: 2026-09-30, exceto `claude-fable-5-2` e `claude-haiku-5-5`, lidos em 2026-12-07, e `claude-sonnet-5-5`, `gpt-5.6-sol`, `gpt-6.2-astra`, `gpt-6.2-sol`, `gpt-6.1-terra`, `gpt-6-luna`, `gemini-2.5-pro` e as sete linhas do Gemini que a página de preços do Google ainda lista (`gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-3.5-flash-lite`, `gemini-3.1-pro-preview`, `gemini-3.1-flash-lite`, `gemini-3-flash-preview` e `gemini-2.5-flash-lite`), lidos em 2026-12-08. O [docs/PRICING-SOURCES.md](PRICING-SOURCES.md) registra o que foi lido onde e o que é ambíguo. Três modelos não têm preço verificado, cinco linhas mantêm um preço anterior diante de uma mudança com data, e alguns preços trazem uma data que vai mudá-los.

<details>
<summary>A tabela de preços, os modelos não verificados e os preços com data</summary>

Um `-` significa que o provedor não publica um preço separado, então vale o preço de entrada (as escritas de cache de 1 hora recorrem primeiro ao preço de escrita de 5 minutos).

<!-- generated: prices -->

| Model | Input | Cached input | Output | Cache write (5 min) | Cache write (1 h) | Source | Checked |
|---|---|---|---|---|---|---|---|
| `claude-fable-5` | 10.00 | 1.00 | 50.00 | 12.50 | 20.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-09-30 |
| `claude-fable-5-1` | 10.00 | 0.25 | 50.00 | 12.50 | 20.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-09-30 |
| `claude-fable-5-2` | 8.00 | 0.20 | 40.00 | 10.00 | 16.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-12-07 |
| `claude-haiku-4-5` | 1.00 | 0.10 | 5.00 | 1.25 | 2.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-09-30 |
| `claude-haiku-5-5` | 0.10 | 0.01 | 0.50 | 0.125 | 0.20 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-12-07 |
| `claude-opus-4-8` | 5.00 | 0.50 | 25.00 | 6.25 | 10.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-09-30 |
| `claude-opus-5` | 5.00 | 0.50 | 25.00 | 6.25 | 10.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-09-30 |
| `claude-opus-5-5` | 4.00 | 0.20 | 20.00 | 5.00 | 8.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-09-30 |
| `claude-sonnet-5` | 2.00 | 0.20 | 10.00 | 2.50 | 4.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-09-30 |
| `claude-sonnet-5-5` | 2.00 | 0.10 | 10.00 | 2.50 | 4.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-12-08 |
| `gemini-2.5-flash` | 0.30 | 0.03 | 2.50 | - | - | <https://ai.google.dev/gemini-api/docs/pricing> | 2026-09-30 |
| `gemini-2.5-flash-lite` | 0.10 | 0.01 | 0.40 | - | - | <https://aistudio.google.com/docs/pricing.md> | 2026-12-08 |
| `gemini-2.5-pro` | 1.50 | 0.15 | 7.50 | - | - | <https://aistudio.google.com/docs/deprecations.md> | 2026-12-08 |
| `gemini-3-flash` | unverified | unverified | unverified | - | - | <https://ai.google.dev/gemini-api/docs/pricing> | 2026-09-30 |
| `gemini-3-flash-preview` | 0.50 | 0.05 | 3.00 | - | - | <https://aistudio.google.com/docs/pricing.md> | 2026-12-08 |
| `gemini-3-pro-preview` | unverified | unverified | unverified | - | - | <https://ai.google.dev/gemini-api/docs/deprecations> | 2026-09-30 |
| `gemini-3.1-flash-lite` | 0.25 | 0.025 | 1.50 | - | - | <https://aistudio.google.com/docs/pricing.md> | 2026-12-08 |
| `gemini-3.1-pro-preview` | 2.00 | 0.20 | 12.00 | - | - | <https://aistudio.google.com/docs/pricing.md> | 2026-12-08 |
| `gemini-3.5-flash` | 1.50 | 0.15 | 9.00 | - | - | <https://ai.google.dev/gemini-api/docs/pricing> | 2026-09-30 |
| `gemini-3.5-flash-lite` | 0.30 | 0.03 | 2.50 | - | - | <https://aistudio.google.com/docs/pricing.md> | 2026-12-08 |
| `gemini-3.6-flash` | 1.50 | 0.15 | 7.50 | - | - | <https://aistudio.google.com/docs/pricing.md> | 2026-12-08 |
| `gemini-3.7-flash` | 0.75 | 0.075 | 3.75 | - | - | <https://ai.google.dev/gemini-api/docs/pricing> | 2026-09-30 |
| `gemini-3.8-flash` | 1.50 | 0.15 | 7.50 | - | - | <https://aistudio.google.com/docs/pricing.md> | 2026-12-08 |
| `codex-auto-review` | unverified | unverified | unverified | - | - | <https://learn.chatgpt.com/docs/sandboxing/auto-review> | 2026-09-30 |
| `gpt-5.6-luna` | 0.20 | 0.02 | 1.20 | 0.25 | - | <https://developers.openai.com/api/docs/pricing.md> | 2026-09-30 |
| `gpt-5.6-sol` | 5.00 | 0.50 | 30.00 | 6.25 | - | <https://developers.openai.com/api/docs/pricing.md> | 2026-12-08 |
| `gpt-5.6-terra` | 2.00 | 0.20 | 12.00 | 2.50 | - | <https://developers.openai.com/api/docs/pricing.md> | 2026-09-30 |
| `gpt-6-astra` | 10.00 | 1.00 | 50.00 | 12.50 | - | <https://developers.openai.com/api/docs/pricing> | 2026-09-30 |
| `gpt-6-luna` | 0.10 | 0.01 | 0.50 | 0.125 | - | <https://developers.openai.com/api/docs/pricing.md> | 2026-12-08 |
| `gpt-6-sol` | 2.00 | 0.20 | 10.00 | 2.50 | - | <https://developers.openai.com/api/docs/models/gpt-6-sol> | 2026-09-30 |
| `gpt-6.1-sol` | 2.00 | 0.10 | 10.00 | 2.50 | - | <https://developers.openai.com/api/docs/pricing> | 2026-09-30 |
| `gpt-6.1-terra` | 1.00 | 0.05 | 5.00 | 1.25 | - | <https://developers.openai.com/api/docs/pricing.md> | 2026-12-08 |
| `gpt-6.2-astra` | 8.00 | 0.40 | 40.00 | 10.00 | - | <https://developers.openai.com/api/docs/pricing.md> | 2026-12-08 |
| `gpt-6.2-sol` | 2.00 | 0.10 | 10.00 | 2.50 | - | <https://developers.openai.com/api/docs/pricing.md> | 2026-12-08 |
| `grok-4.7` | 2.00 | 0.50 | 6.00 | - | - | <https://docs.x.ai/developers/models/grok-4.7> | 2026-09-30 |

<!-- /generated -->

Grafias com data e grafias de provedores de nuvem desses ids resolvem para a mesma linha por meio da lista `aliases:` do arquivo. A tabela é gerada a partir de `src/agentfare/data/pricing.yaml`, e um teste falha quando os dois diferem.

Três modelos não têm preço verificado, então o gasto deles fica fora dos totais em dólar e é nomeado em um aviso:

- `codex-auto-review` é o alias interno do revisor do Codex. A OpenAI não publica página de modelo nem preço para ele e não nomeia o modelo por trás.
- `gemini-3-flash` é um id que o Gemini CLI 0.60.0 usa e que a página de preços do Google não lista (ela lista `gemini-3-flash-preview`).
- `gemini-3-pro-preview` foi desativado em 2026-03-09 e não está mais na página de preços.

Cinco linhas mantêm um preço anterior diante de uma mudança com data:

- `claude-sonnet-5-5`: as leituras de cache custavam $0.20 por 1M de tokens do lançamento do modelo, em 2026-09-28, até 2026-10-06, e custam $0.10 desde 2026-10-07: as notas de versão do provedor dão o dia. A linha guarda $0.10 e mantém $0.20 para os dias anteriores ([Um preço que mudou](#um-preço-que-mudou)). Uma sessão anterior a esse dia é cobrada como foi faturada, e as sessões do `agentfare demo`, que são de setembro de 2026, estão entre elas.
- `gemini-2.5-pro`: a página de descontinuação do Google diz que a partir de 2026-12-01 os pedidos da API são redirecionados automaticamente para o Gemini 3.8 Flash nas tarifas dele. O uso até 2026-11-30 mantém $1.25 de entrada, $0.125 de leitura de cache e $10.00 de saída (as sessões do `agentfare demo` são de setembro de 2026 e não mudam); de 2026-12-01 a 2026-12-31 é cobrado a $0.75, $0.075 e $3.75; a partir de 2027-01-01 a $1.50, $0.15 e $7.50 ([Um preço que mudou](#um-preço-que-mudou)).
- `gemini-3.6-flash`: o preço introdutório é $0.75 de entrada, $0.075 de leitura de cache e $3.75 de saída até 2026-12-31, e a página de preços do Google lista $1.50, $0.15 e $7.50 a partir de 2027-01-01. A linha guarda os preços de 2027-01-01 e mantém os introdutórios até 2026-12-31 em `before` ([Um preço que mudou](#um-preço-que-mudou)).
- `gemini-3.8-flash`: o preço introdutório é $0.75 de entrada, $0.075 de leitura de cache e $3.75 de saída até 2026-12-31, e a página de preços do Google lista $1.50, $0.15 e $7.50 a partir de 2027-01-01. A linha guarda os preços de 2027-01-01 e mantém os introdutórios até 2026-12-31 em `before` ([Um preço que mudou](#um-preço-que-mudou)).
- `gpt-5.6-sol`: o preço promocional ($4.00 de entrada, $0.40 de leitura de cache, $5.00 de escrita de cache e $20.00 de saída) valeu pelo menos até 2026-11-21 e acabou; em 2026-12-08 a página de preços lista $5.00 de entrada, $0.50 de leitura de cache, $6.25 de escrita de cache e $30.00 de saída. Como nenhuma página informa o dia exato do fim, a linha guarda o preço de lista e mantém o promocional até 2026-11-21, com 2026-11-22 como o primeiro dia possível do preço de lista ([Um preço que mudou](#um-preço-que-mudou)); o uso entre 2026-11-22 e o fim real da promoção fica contado a mais.

Outros preços trazem uma data que vai mudá-los:

- `gemini-3.7-flash` tinha preço introdutório até 2026-12-31 e não aparece mais na página de preços do Google (lido em 2026-09-30).
- `gemini-3.1-flash-lite` está listado para desativação em 2027-05-07, na melhor das hipóteses.
- `claude-haiku-4-5` está ativo, e a página de descontinuações dá 2026-10-15 como a data mais próxima de aposentadoria.

A tabela guarda o nível base: processamento padrão e prompts abaixo do limite de contexto longo (no `claude-haiku-5-5`, prompts de até 100.000 tokens; um prompt maior custa cinco vezes mais). Sobretaxas de contexto longo, modo rápido, preços de lote e regionais e tarifas de armazenamento de cache não são modelados, e a nota de cada modelo no arquivo de preços diz quais regras se aplicam a ele.

</details>

### Substituindo preços

Um arquivo em `~/.agentfare/pricing.yaml` (ou o caminho em `pricing_file:` do `config.yaml`) substitui a tabela embutida por completo, então um modelo que falta no seu arquivo conta como fora da tabela de preços. Comece de uma cópia e depois adicione um modelo ou troque um valor `unverified` por um número:

```sh
mkdir -p ~/.agentfare
table=$(agentfare prices --json | python3 -c 'import json, sys; print(json.load(sys.stdin)["pricing"]["path"])')
cp "$table" ~/.agentfare/pricing.yaml
agentfare prices    # names the file in use on its first line
```

Uma cópia não acompanha as versões seguintes, então compare-a com a tabela embutida depois de uma atualização ou apague-a para voltar aos preços do pacote. Tanto `agentfare prices` quanto `agentfare doctor` avisam quando a tabela embutida tem modelos ausentes no arquivo de substituição. Dê a todo modelo `input`, `cached_input` e `output`, cada um um número ou a palavra `unverified`. Um modelo sem preço de `input` ou de `output` fica fora dos totais em dólar, e um `cached_input`, `cache_write` ou `cache_write_1h` ausente é cobrado ao preço de entrada (as escritas de 1 hora, primeiro ao preço de escrita de 5 minutos). O [docs/PRICING-SOURCES.md](PRICING-SOURCES.md#overriding-or-adding-prices) mostra um exemplo completo.

### Modelos locais e hospedados por você

Um modelo rodando no seu próprio hardware não tem fatura de API por token, então é comum colocar `0` no arquivo de substituição. Inferência local não é grátis: ela consome energia elétrica, ocupa o hardware que você pagou, roda na velocidade de tokens e no limite de contexto da máquina, e pode lidar com chamadas de ferramentas de forma diferente do modelo hospedado.

Quando o `advise` compara uma sessão com um modelo precificado a `$0` na tabela, ele não rotula mais a troca como `(free)`: imprime `priced at $0 in table; excludes power, hardware and speed` (e `$0 in table, excludes local cost` nos relatórios semanais). Se quiser que o `advise` e o `summary` reflitam um custo local estimado em vez de `$0`, informe sua própria estimativa por milhão de tokens em `~/.agentfare/pricing.yaml` (por exemplo a partir da potência medida da máquina, tarifa de energia, amortização do hardware e taxa de tokens observada) e registre as premissas na `note` da linha.

### Um preço que mudou

Uma linha guarda o que o modelo custa agora. Quando um provedor muda um preço, ponha os números novos na linha e guarde em `before` o que o modelo custava até então, com o primeiro dia do preço novo:

```yaml
models:
  example-model:
    input: 2.0
    cached_input: 0.10
    output: 10.0
    before:
      - until: 2026-10-07
        input: 2.0
        cached_input: 0.20
        output: 10.0
```

Aqui as leituras de cache custam $0.20 por 1M de tokens até 2026-10-06 e $0.10 a partir de 2026-10-07. O uso é cobrado ao que o modelo custava na janela de 15 minutos em que foi gasto ([O dinheiro é atribuído a quando foi gasto](HOW-IT-WORKS.pt-BR.md#o-dinheiro-é-atribuído-a-quando-foi-gasto)), então uma sessão anterior a esse dia mantém o seu preço e uma que atravessa o dia é dividida às 00:00 UTC. Uma linha sem `before` cobra todo o seu histórico aos números que ela guarda. O `agentfare prices` lista os preços anteriores abaixo da tabela, e o `--json` os traz em `before`.

<details>
<summary>As regras do <code>before</code> e os lugares que não têm janela para se guiar</summary>

- `until` é o primeiro dia do preço seguinte, escrito `YYYY-MM-DD`. Os dias são UTC, seja qual for o seu `timezone`. Os provedores publicam o dia de uma mudança e não a hora, então o uso a poucas horas de uma mudança pode ser cobrado pelo outro lado dela.
- Uma entrada é um preço inteiro. Ela informa `input` e `output` como números, e um preço que ela omite não era publicado na época, então vale o preço de entrada, como em uma linha. Nada é copiado da linha, e `unverified` não é aceito.
- Várias entradas vão da mais antiga para a mais nova, no máximo 20 por modelo. Uma linha cujo `input` ou `output` é `unverified` não pode ter nenhuma.
- O `advise` decide trocar ou manter pelos tokens da sessão inteira, que não têm janela, então a decisão usa o que os modelos custavam no dia em que a sessão começou. O dinheiro que ele mostra, e que o `report` mostra, continua cobrado janela a janela.
- O `agentfare run` cobra a sua estimativa e a sua linha de base ao que os modelos custam hoje, mesmo quando o histórico por trás da estimativa é anterior a uma mudança.
- O `agentfare models` coloca o preço de tabela de um modelo ao lado do preço que você efetivamente pagou. O preço de tabela é o que a linha guarda, o mais novo, também em um período anterior a uma mudança.
- O `agentfare prices --refresh` compara uma página com o preço em vigor hoje, então uma mudança escrita antes do seu dia é comparada com o preço anterior até esse dia. O `--write` mantém o `before` como está e data uma linha confirmada como antes. Em uma mudança escrita antes do seu dia, essa data diz que a página mostrava o preço anterior: os números da linha ainda não estão em página nenhuma.

</details>

### Faixas de tamanho de prompt

Modelos cujo provedor cobra mais caro em prompts longos podem declarar `prompt_tiers` em ordem crescente com `above_tokens` (estritamente maior que o limite) e preços verificados completos (`input` e `output` obrigatórios; campos opcionais não são copiados da linha base):

```yaml
models:
  example-model:
    input: 1.0
    cached_input: 0.10
    output: 5.0
    prompt_tiers:
      - above_tokens: 100000
        input: 5.0
        cached_input: 0.50
        output: 25.0
```

`ModelPrice.for_prompt(prompt_tokens)` e `usage_cost_ucents(usage, price, prompt_tokens=...)` selecionam a faixa correspondente, e `agentfare prices --json` inclui `prompt_tiers` nas linhas que os declaram. Relatórios agregados por sessão ainda não têm o tamanho de prompt por requisição, então continuam cobrando pela linha base.

### Conferindo os preços

```sh
agentfare prices --refresh
```

Este é o único comando que usa a rede. Ele baixa a página de origem de cada modelo uma vez, compara o que encontra com a tabela e nunca edita um preço.

<details>
<summary>Como a conferência funciona e o que ela não consegue verificar</summary>

Ele baixa a página de origem de cada modelo uma vez (sem cookies, no máximo 5 MB e 60 segundos por página), transforma em texto, encontra a primeira tabela que mostra o nome do modelo e liga cada número ao seu rótulo. Cada modelo termina como `confirmed`, `changed?` (um preço difere ou está ausente, e os dois valores são impressos), `not-found` ou `error`. Acrescente `--unverified` para conferir só as linhas não verificadas. Uma fonte cujo host é loopback, privado, link-local ou não especificado, ou que resolve para um desses, é recusada com um erro (um redirecionamento para um deles também), a menos que você passe `--allow-private-hosts`; a tabela do pacote nomeia apenas hosts públicos. A página de preços do Google é lida na versão Markdown, que é escrita em Markdoc: ali uma tabela é uma lista entre `{% table %}` e `{% /table %}` e é lida linha por linha, o título de uma aba (`{% tab title="Batch" %}`) é a legenda da tabela abaixo dele, e um título de seção é lido como o id que ele traz (`{% id="gemini-3.8-flash-tts" %}`).

Ele nunca edita um preço. O `--write` grava a tabela no arquivo de substituição `~/.agentfare/pricing.yaml` e põe `checked` na data de hoje só para os modelos confirmados. Ele não consegue verificar páginas que desenham seus preços com JavaScript, um preço que a página informa só como um multiplicador, como "cache writes cost 1.25x input", nem as regras de nível e de contexto longo guardadas em cada nota. Só contam os números padrão da primeira tabela, não as taxas de Batch, Fast ou contexto longo: uma tabela cujo título começa pelo nome de outro nível (Batch, Flex, Priority, Fast, Ultrafast) é pulada, e um modelo que só aparece nela volta como `not-found`. Uma linha confirmada significa que os números estão na página sob os seus rótulos, não que a linha esteja completa. O código de saída é 1 quando nenhum modelo pôde ser conferido.

</details>
