[English](LIMITATIONS.md) | **Português (Brasil)**

# Limitações

Os números do AgentFare são estimativas. Leia esta lista antes de agir com base em um deles.

## O que os números significam

* As economias são estimativas. Elas recalculam as mesmas contagens de tokens em outro modelo, então tokenizadores, novas tentativas, raciocínio e cache podem mover o custo real em qualquer direção. A qualidade das respostas não é medida de modo algum. Veja [O que o roteador não mede](CONFIGURATION.pt-BR.md#o-que-o-roteador-não-mede).
* Os valores em dólar são os preços de tabela da API do provedor aplicados aos tokens dos seus logs. Em uma assinatura de preço fixo, eles mostram o que o mesmo uso custaria pela API, o que ajuda a comparar sessões e modelos e não é a sua fatura.
* O `advise` compara preços e não verifica o que o seu agente consegue rodar. Por padrão, ele compara as sessões leves e médias de todos os agentes com o `gpt-6.1-sol`, que um agente de outro fornecedor normalmente não consegue rodar. Aponte `router.recommend` para um modelo que o seu próprio agente suporte (veja [Ajustes](CONFIGURATION.pt-BR.md#ajustes)).
* Os limites padrão são os tercis arredondados de 470 sessões com prompts de uma máquina (Claude Code e Codex CLI). Confira-os contra a sua própria distribuição antes de confiar nos níveis.
* Threads de subagente dominam a contagem de sessões do Codex. Na máquina em que os padrões foram calibrados, 87% de 2.170 sessões do Codex eram threads de subagente ou de revisão automática que ninguém iniciou. Elas estão nos totais, e você não escolheu o modelo delas.
* Os preços são um instantâneo: cada linha traz a data em que foi lida, a mais antiga 2026-09-30, e alguns deles expiram em datas nomeadas (veja [Fontes de preços](PRICES.pt-BR.md#fontes-de-preços)).

## O que não é contado

* O Claude cobra algumas chamadas que ele nunca escreve no log da sessão, como geração de títulos, resumos e compactação, então sessões curtas do Claude podem aparecer abaixo do real. Requisições de busca na web (US$ 0,01 cada) também não têm preço.
* As chamadas que o Gemini CLI faz fora do chat (o roteador dele, resumos de compactação, ferramentas de web) não estão nos arquivos de sessão e, portanto, nem nos totais.
* O `codex-auto-review` não tem preço publicado, então o gasto dele fica fora de todo total em dólar até você mesmo definir um preço.
* O Codex pode comprimir os logs das conversas em que não escreve há uma semana (`.jsonl.zst`). O AgentFare lê esses arquivos com `compression.zstd` no Python 3.14 ou mais novo e com `backports.zstd` no Python 3.11 a 3.13. Quando nenhum dos dois está instalado, ele os encontra, avisa quantos deixou de fora, e as sessões deles faltam em todo total (veja [Codex CLI](LOG-FORMATS.md#codex-cli)).
* Uma linha de um log do Codex com mais de 128 MiB não é lida inteira: só o horário dela conta. A maior linha encontrada até agora é a saída de 75 MiB de uma chamada de ferramenta (veja [Codex CLI](LOG-FORMATS.md#codex-cli)).
* Sobretaxas de contexto longo, modo rápido, preços de lote e regionais e tarifas de armazenamento de cache não são modelados. A tabela guarda o nível base.

## Velocidade e atualidade

* O primeiro ingest de um histórico grande leva cerca de um minuto. Os seguintes leem só os arquivos que mudaram.
* O `run` nunca faz ingest, então o orçamento de tokens e a base de comparação dele (o modelo com mais gasto nos últimos 30 dias do banco de dados) são tão atuais quanto o seu último `agentfare ingest`. A base de comparação também nem sempre é o que você teria rodado para essa tarefa em particular.
* Uma sessão longa é dividida pelo horário de cada resposta em janelas de 15 minutos, e cada janela pertence ao dia e à semana em que cai, então uma visão por período de uma sessão que atravessa a meia-noite ou o limite de uma semana mostra só a parte dela.

## Plataformas e estado do projeto

* O parser do Gemini CLI é verificado contra o código-fonte do CLI e o gravador de sessões dele, não contra conversas reais.
* O autor só usou o AgentFare no Linux. O CI roda a suíte de testes em Ubuntu e macOS, e o macOS não foi testado à mão. O Windows não é um alvo. O commit `5aa2e29` adicionou fallbacks multiplataforma para flags POSIX de arquivo (`O_NOFOLLOW`, `O_NONBLOCK`, `fchmod`), sinais (`SIGQUIT`, `SIGHUP`), `/dev/tty`, URIs somente leitura do SQLite e extensões de executáveis, mas o Windows não está na matriz de CI, `tzdata` não é declarado em `pyproject.toml` (fusos IANA nomeados exigem instalar `tzdata` no Windows), a suíte de testes ainda usa verificações exclusivas de POSIX (`os.geteuid`, `termios`, `os.mkfifo`, `socket.sendmsg`, permissões `0600`/`0700`) e logs reais de agentes no Windows nunca foram testados.
* O AgentFare ainda não está no PyPI. Instale a partir do GitHub, de um wheel ou de um clone.
* A versão é 0.2.0 e o projeto é alfa. O esquema do banco de dados tem versão e é atualizado no próprio lugar, a tabela de preços tem data por linha, e as chaves do `--json` são o que os scripts devem ler.

<details>
<summary>Detalhes finos: fusos horários, arredondamento, arquivos duplicados e a conferência contra o custo do próprio Claude Code</summary>

* Os contadores de uma sessão (chamadas de ferramentas, arquivos, prompts, tempo ativo) e a pontuação dela continuam sendo da sessão inteira, então a parte de uma semana em uma sessão longa pode parecer grande ao lado de uma contagem curta de chamadas de ferramentas. Uma resposta sem horário utilizável conta no momento em que a sessão começou.
* Dias e semanas seguem o `timezone` da configuração, então um total semanal pode diferir da mesma semana em outro fuso. Se o `timezone: local` não puder ser lido como um fuso com regras de horário de verão, o AgentFare avisa e usa o deslocamento UTC de hoje o ano todo, então um dia perto de uma mudança de relógio pode cair na data errada.
* Cada (sessão, modelo, janela) é precificada e arredondada por conta própria. Com um preço que é uma fração de microcentavo por token (por exemplo $0.075 por milhão), a soma das janelas pode diferir do cálculo da sessão inteira de uma vez em no máximo meio microcentavo por janela, muito abaixo de um centavo.
* Quando a mesma sessão está em dois arquivos de log que nenhum parser une, como um log arquivado e a cópia ativa dele, só a cópia com mais tokens é guardada. Se as cópias contêm partes diferentes da sessão, ela aparece abaixo do real. Um aviso conta essas sessões.
* A contagem de `prompts` do Gemini CLI pode sair alta, porque o CLI reenvia o histórico como mensagens de usuário comuns em algumas situações.
* O parser do Claude foi conferido contra os números do próprio Claude Code. Alguns arquivos de sessão trazem registros `cost-state` com os totais de tokens do Claude e o custo calculado por ele, que o AgentFare ignora. Nos 44 pares (sessão, modelo) de uma máquina que têm os dois, 16 batem exatamente, 27 dentro de 1% e 38 dentro de 10%. Dos 17 pares cujos quatro baldes de tokens concordam, cada um, dentro de 1%, o preço calculado aqui é igual ao `costUSD` até o microcentavo em 16 e fica dentro de 0,1% no outro.

</details>
