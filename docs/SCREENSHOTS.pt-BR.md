[English](SCREENSHOTS.md) | **Português (Brasil)**

# Capturas de tela

Todas as imagens desta página vêm das 45 sessões inventadas do `agentfare demo`. Nenhuma é a gravação do trabalho de uma pessoa real.

## Para onde o dinheiro foi

![Captura de tela do terminal com agentfare summary: gasto por modelo e por projeto em 45 sessões inventadas, US$ 193,96 no total e um modelo de fora por falta de preço verificado](images/summary.png)

O `agentfare summary` soma o gasto por modelo, projeto e dia. Um modelo sem preço verificado fica fora do total, que então termina em `+`, e um aviso o nomeia.

## Onde um modelo mais barato teria dado conta

![Captura de tela do terminal com agentfare advise: três sessões do Codex no gpt-6-astra que o gpt-6.1-sol provavelmente teria resolvido por cerca de um quinto do preço, e a economia por semana ISO](images/advise.png)

O `agentfare advise` recalcula cada sessão em um modelo mais barato quando o tamanho dela indica que isso é razoável e imprime o motivo em uma linha. A tabela no fim soma tudo por semana.

## Escolha um modelo antes de a tarefa começar

![Captura de tela do terminal com agentfare run em simulação para uma tarefa pesada: o roteador mantém o claude-opus-5-5 e mostra as palavras-chave que decidiram](images/run.png)

Uma tarefa pesada mantém o modelo pesado, e o painel mostra quais palavras e tamanhos decidiram. Uma tarefa leve passa para um modelo mais barato e mostra a economia estimada (há uma captura dela em Mais capturas de tela).

## O relatório semanal

O `agentfare report --format html` gera uma página autocontida, sem script e sem referência à rede. Ela segue o esquema de cores de quem a abre e tem um layout para celular. Os nomes de projeto aparecem como `Project A`, `Project B`, a menos que você passe `--show-projects`. Clique em uma imagem para vê-la em tamanho real.

<p>
  <a href="images/report-dark.png"><img src="images/report-dark.png" alt="O relatório semanal no tema escuro: US$ 51,05 gastos na semana 2026-W40, uma economia de 26,4% nas sessões que o usuário iniciou, barras por modelo, agente e dia, e as maiores economias" width="49%"></a>
  <a href="images/report-light.png"><img src="images/report-light.png" alt="O mesmo relatório semanal no tema claro" width="49%"></a>
</p>

<details>
<summary>O mesmo relatório em um celular</summary>

<p>
  <a href="images/report-mobile.png"><img src="images/report-mobile.png" alt="O mesmo relatório semanal em uma tela de celular de 390 pixels de largura" width="390"></a>
</p>

</details>

<details>
<summary>Mais capturas de tela: uma tarefa leve, models, sessions e prices</summary>

![Captura de tela do terminal com agentfare run em simulação para uma tarefa leve do Codex: o roteador escolhe o gpt-6.1-sol e estima uma economia de 81,3% em relação ao gpt-6-astra](images/run-light.png)

![Captura de tela do terminal com agentfare models: modelos ordenados por gasto, com o preço pago por milhão de tokens ao lado do preço de tabela](images/models.png)

![Captura de tela do terminal com agentfare sessions: uma linha por sessão com agente, projeto, modelo, tempo ativo, contadores, tokens e custo](images/sessions.png)

![Captura de tela do terminal com agentfare prices: a tabela de preços com os modelos não verificados em âmbar](images/prices.png)

</details>
