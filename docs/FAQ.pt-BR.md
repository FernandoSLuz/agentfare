[English](FAQ.md) | **Português (Brasil)**

# Perguntas frequentes e solução de problemas

Comece pelo `agentfare doctor`. Ele confere a instalação, a configuração, as pastas de logs, o banco de dados, a tabela de preços e o seu ambiente, imprime `ok`, `warn` ou `fail` para cada item e dá uma correção concreta para toda linha que não está `ok`. Ele só olha: não abre nenhum arquivo de log, não grava nada e não usa a rede. O código de saída é 1 quando uma verificação falha e 0 caso contrário, e o `agentfare doctor --json` imprime as mesmas verificações como dados, que é o que se cola em um relatório de bug. A saída em texto escreve a sua pasta pessoal como `~`, mas o JSON tem caminhos completos, então troque o seu nome de usuário neles antes de colar.

![Captura de tela do terminal com agentfare doctor em uma máquina pronta: Python, o pacote, o PATH, a configuração, as três pastas de logs, o diretório de dados, a tabela de preços e o ambiente mostram ok](images/doctor.png)

<details>
<summary>agentfare: command not found</summary>

O instalador pôs o comando em uma pasta que o seu shell não procura. O `uv tool update-shell` ou o `pipx ensurepath` a adiciona, e um novo terminal passa a enxergá-la. Até lá, rode o comando pelo caminho completo: `~/.local/bin/agentfare` para o uv e o pipx, e `~/.venvs/agentfare/bin/agentfare` para a instalação pelo pip dos [Primeiros passos](GETTING-STARTED.pt-BR.md#1-instale) (ou ative esse ambiente antes). O `~/.local/bin/agentfare doctor` nomeia a pasta a adicionar.

</details>

<details>
<summary>O pip diz que o pacote exige outro Python</summary>

O AgentFare precisa do Python 3.11 ou mais novo, e o seu `python3` é mais antigo (o `python3 --version` mostra). O uv baixa um Python mais novo sozinho, então o `uv tool install` funciona como está escrito. Com o pip ou o pipx, instale antes o Python 3.11 ou mais novo e crie o ambiente virtual com ele, por exemplo `python3.12 -m venv ~/.venvs/agentfare`.

</details>

<details>
<summary>Nenhuma sessão encontrada, ou os números vêm vazios</summary>

Rode o `agentfare doctor`. As linhas `claude logs`, `codex logs` e `gemini logs` dizem quais pastas existem e quantos arquivos cada uma tem, e o `agentfare config` lista as pastas em uso e marca as que faltam. Se um agente guarda os logs em outro lugar, defina `CLAUDE_CONFIG_DIR`, `CODEX_HOME` ou `GEMINI_CLI_HOME`, ou liste as pastas em `sources:` na configuração. O `agentfare init --dry-run` mostra o que uma execução de verdade leria. Um filtro `--since`, `--project` ou `--agent` que não casa com nada também dá um resultado vazio, e então a mensagem diz quais datas têm dados.

</details>

<details>
<summary>Os números parecem errados ou menores que a fatura do meu provedor</summary>

Confira o que o número representa. O AgentFare calcula o preço dos tokens dos logs de sessão pelos preços de tabela da API do provedor, então ele difere de uma fatura ou de uma assinatura. Ele também deixa de fora algumas chamadas que os agentes nunca registram e qualquer modelo sem preço verificado (veja as [Limitações](LIMITATIONS.pt-BR.md)). O `agentfare summary` termina o total com `+` quando um modelo ficou de fora, e o aviso abaixo dele nomeia o modelo. Se os totais parecem velhos, rode o `agentfare ingest`. Se você mudou o `idle_gap_minutes` ou instalou uma versão nova, a próxima execução lê todos os logs de novo sozinha.

</details>

<details>
<summary>Um aviso sobre um modelo sem preço verificado</summary>

A tabela de preços não tem um preço confirmado para esse modelo, então os tokens dele não entram em nenhum valor em dólar. O `agentfare prices --unverified` lista as linhas afetadas. Para contar o modelo, leia o preço dele na página do provedor e adicione-o ao seu próprio arquivo de preços ([Substituindo preços](PRICES.pt-BR.md#substituindo-preços)). O `agentfare prices --refresh` confere a tabela de novo contra as páginas oficiais e não edita nada.

</details>

<details>
<summary>A primeira execução é lenta</summary>

A primeira varredura lê todos os logs que você tem, o que leva cerca de um minuto em um histórico grande, e imprime `first run: reading your agent logs into a local database; this can take a minute` no stderr. As execuções seguintes leem só os arquivos que mudaram. O `agentfare init` é o melhor lugar para esperar por ela. O `--no-ingest` pula a varredura e usa o banco de dados como está.

</details>

<details>
<summary>error: cannot use the database, ou o banco de dados foi gravado por um agentfare mais novo</summary>

A primeira significa que o arquivo está danificado e a segunda significa que um AgentFare mais novo o gravou. A mensagem nomeia o arquivo. Para um arquivo danificado, apague-o e o próximo comando o reconstrói a partir dos logs que ainda existirem. Logs que um agente já apagou não estão em um banco reconstruído, então copie o arquivo antes se você precisa desse histórico. Para a segunda, atualize o AgentFare.

</details>

<details>
<summary>Como eu zero tudo?</summary>

Apague o banco de dados. O próximo comando que precisar de dados (ou o `agentfare init`) o reconstrói a partir dos logs que ainda existirem. Apague também o `~/.agentfare/config.yaml` se quiser os ajustes padrão de volta:

```sh
rm ~/.agentfare/agentfare.db
agentfare init
```

O `agentfare ingest --full` lê todos os logs de novo sem apagar nada.

</details>

<details>
<summary>Como deixo um projeto de fora?</summary>

O AgentFare 0.2.0 não tem um ajuste de exclusão. Os relatórios já escondem os nomes de projeto, a menos que você passe `--show-projects`, e o `--project` mostra um projeto. Para manter as sessões de um projeto fora do banco de dados, aponte `sources` para as pastas que você quer. O Claude Code guarda uma pasta por projeto em `~/.claude/projects`, então você pode listar todas menos uma. Depois apague o banco de dados para que as linhas antigas saiam e rode o `agentfare ingest`. Os logs do Codex CLI e do Gemini CLI não são agrupados por projeto, então isso funciona só para o Claude Code.

</details>

<details>
<summary>Onde o AgentFare guarda os dados dele?</summary>

Em `~/.agentfare`: o banco de dados `agentfare.db` e os arquivos `config.yaml` e `pricing.yaml`, se você os criou. O `AGENTFARE_HOME` ou o `--home` move a pasta. O banco de dados guarda contagens e ids, nunca os seus prompts, respostas ou arquivos ([Privacidade](HOW-IT-WORKS.pt-BR.md#privacidade)). Um relatório é gravado onde você mandar (`-o`), ou na pasta atual como `agentfare-report-<semana>.html`.

</details>

<details>
<summary>Ele envia os meus dados para algum lugar?</summary>

Não. O único comando que abre uma conexão é o `agentfare prices --refresh`, e ele só baixa as páginas de preços dos provedores. Um teste falha se qualquer outro módulo conseguir alcançar a rede.

</details>

<details>
<summary>Como desinstalo e apago os meus dados?</summary>

Remova o programa com o comando que corresponde à sua instalação (`uv tool uninstall agentfare`, `pipx uninstall agentfare` ou `pip uninstall agentfare`) e depois apague a pasta de dados:

```sh
rm -r ~/.agentfare
```

Se você instalou o autocompletar com `agentfare --install-completion`, remova a linha que ele acrescentou ao arquivo de inicialização do seu shell e o script de autocompletar que essa linha carrega (no bash é o `~/.bash_completions/agentfare.sh`, e o comando imprimiu o caminho dele).

</details>

<details>
<summary>Por que o advise sugere um modelo que o meu agente não consegue rodar?</summary>

O `advise` compara preços e, por padrão, compara as sessões leves e médias com o `gpt-6.1-sol`. Aponte `router.recommend` para um modelo que o seu agente suporte, por exemplo `claude-sonnet-5-5` para o Claude Code ([Configuração em 60 segundos](CONFIGURATION.pt-BR.md#configuração-em-60-segundos)).

</details>

Se nada disso ajudar, [abra uma issue](https://github.com/FernandoSLuz/agentfare/issues/new/choose) e cole o `agentfare doctor --json` com o seu nome de usuário trocado. Nunca cole os seus logs.
