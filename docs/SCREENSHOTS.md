**English** | [Português (Brasil)](SCREENSHOTS.pt-BR.md)

# Screenshots

Every picture on this page comes from the 45 invented sessions of `agentfare demo`. None of it is a recording of a real person's work.

## Where the money went

![Terminal screenshot of agentfare summary: spend by model and by project for 45 invented sessions, $193.96 in total with one model left out for lack of a verified price](images/summary.png)

`agentfare summary` adds up the spend by model, project and day. A model without a verified price stays out of the total, which then ends in `+`, and a warning names it.

## Where a cheaper model would have done the job

![Terminal screenshot of agentfare advise: three Codex sessions on gpt-6-astra that gpt-6.1-sol would likely have handled for about a fifth of the price, and the savings per ISO week](images/advise.png)

`agentfare advise` re-prices each session on a cheaper model when its size says that is reasonable, and prints the reason in one line. The table at the bottom adds it up per week.

## Pick a model before the task starts

![Terminal screenshot of agentfare run with dry run for a heavy task: the router keeps claude-opus-5-5 and shows the keywords that decided it](images/run.png)

A heavy task keeps the heavy model, and the panel shows which words and sizes decided it. A light task moves to a cheaper model and shows the estimated saving (a screenshot of that is under More screenshots).

## The weekly report

`agentfare report --format html` writes one self-contained page, with no script and no network reference. It follows the colour scheme of the viewer and has a phone layout. Project names appear as `Project A`, `Project B` unless you pass `--show-projects`. Click a picture to see it full size.

<p>
  <a href="images/report-dark.png"><img src="images/report-dark.png" alt="The weekly report in the dark theme: $51.05 spent in week 2026-W40, a 26.4% saving in sessions the user prompted, bars by model, agent and day, and the biggest savings" width="49%"></a>
  <a href="images/report-light.png"><img src="images/report-light.png" alt="The same weekly report in the light theme" width="49%"></a>
</p>

<details>
<summary>The same report on a phone</summary>

<p>
  <a href="images/report-mobile.png"><img src="images/report-mobile.png" alt="The same weekly report on a 390 pixel wide phone screen" width="390"></a>
</p>

</details>

<details>
<summary>More screenshots: a light task, models, sessions and prices</summary>

![Terminal screenshot of agentfare run with dry run for a light Codex task: the router picks gpt-6.1-sol and estimates a saving of 81.3% against gpt-6-astra](images/run-light.png)

![Terminal screenshot of agentfare models: models ranked by spend with the price paid per million tokens next to the list price](images/models.png)

![Terminal screenshot of agentfare sessions: one line per session with agent, project, model, active time, counters, tokens and cost](images/sessions.png)

![Terminal screenshot of agentfare prices: the price table with the unverified models in amber](images/prices.png)

</details>
