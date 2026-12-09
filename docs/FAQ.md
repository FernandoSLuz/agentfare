**English** | [Português (Brasil)](FAQ.pt-BR.md)

# FAQ and troubleshooting

Start with `agentfare doctor`. It checks the install, the config, the log folders, the database, the price table and your environment, prints `ok`, `warn` or `fail` for each, and gives a concrete fix for every line that is not `ok`. It only looks: it opens no log file, writes nothing and uses no network. The exit code is 1 when a check fails and 0 otherwise, and `agentfare doctor --json` prints the same checks as data, which is what to paste into a bug report. The plain output writes your home folder as `~`, but the JSON holds full paths, so replace your user name in them before you paste it.

![Terminal screenshot of agentfare doctor on a machine that is ready: Python, the package, the PATH, the config, the three log folders, the data directory, the price table and the environment all show ok](images/doctor.png)

<details>
<summary>agentfare: command not found</summary>

The installer put the command in a folder that your shell does not search. `uv tool update-shell` or `pipx ensurepath` adds it, and a new terminal picks that up. Until then run it by its full path: `~/.local/bin/agentfare` for uv and pipx, and `~/.venvs/agentfare/bin/agentfare` for the pip install of [Getting started](GETTING-STARTED.md#1-install) (or activate that environment first). `~/.local/bin/agentfare doctor` names the folder to add.

</details>

<details>
<summary>pip says the package requires a different Python</summary>

AgentFare needs Python 3.11 or newer, and your `python3` is older (`python3 --version` shows it). uv fetches a newer Python by itself, so `uv tool install` works as written. With pip or pipx, install Python 3.11 or newer first and build the virtual environment with it, for example `python3.12 -m venv ~/.venvs/agentfare`.

</details>

<details>
<summary>No sessions found, or the numbers are empty</summary>

Run `agentfare doctor`. The lines named `claude logs`, `codex logs` and `gemini logs` say which folders exist and how many files each holds, and `agentfare config` lists the folders in use and marks the missing ones. If an agent keeps its logs elsewhere, set `CLAUDE_CONFIG_DIR`, `CODEX_HOME` or `GEMINI_CLI_HOME`, or list the folders under `sources:` in the config. `agentfare init --dry-run` shows what a real run would read. A `--since`, `--project` or `--agent` filter that matches nothing also gives an empty result, and then the message says which dates do have data.

</details>

<details>
<summary>The numbers look wrong or lower than my provider's bill</summary>

Check what the figure is. AgentFare prices the tokens in your session logs at the provider's API list prices, so it differs from an invoice or a subscription. It also leaves out some calls the agents never log, and any model without a verified price (see [Limitations](LIMITATIONS.md)). `agentfare summary` ends its total with `+` when a model was left out, and the warning under it names the model. If the totals look stale, run `agentfare ingest`. If you changed `idle_gap_minutes` or installed a new release, the next run reads every log again by itself.

</details>

<details>
<summary>A warning about a model without a verified price</summary>

The price table has no confirmed price for that model, so its tokens are not in any dollar figure. `agentfare prices --unverified` lists the affected rows. To count the model, read its price on the provider's page and add it to your own price file ([Overriding prices](PRICES.md#overriding-prices)). `agentfare prices --refresh` re-checks the table against the official pages and edits nothing.

</details>

<details>
<summary>The first run is slow</summary>

The first scan reads every log you have, which takes about a minute on a large history, and it prints `first run: reading your agent logs into a local database; this can take a minute` on stderr. Later runs read only the files that changed. `agentfare init` is the best place to wait for it. `--no-ingest` skips the scan and uses the database as it is.

</details>

<details>
<summary>error: cannot use the database, or the database was written by a newer agentfare</summary>

The first means the file is damaged and the second means a newer AgentFare wrote it. The message names the file. For a damaged file, delete it and the next command rebuilds it from the logs that still exist. Logs an agent has already deleted are not in a rebuilt database, so copy the file first if you need that history. For the second, upgrade AgentFare.

</details>

<details>
<summary>How do I reset everything?</summary>

Delete the database. The next command that needs data (or `agentfare init`) rebuilds it from the logs that still exist. Delete `~/.agentfare/config.yaml` too if you want the default settings back:

```sh
rm ~/.agentfare/agentfare.db
agentfare init
```

`agentfare ingest --full` re-reads every log without deleting anything.

</details>

<details>
<summary>How do I leave a project out?</summary>

AgentFare 0.2.0 has no exclude setting. Reports already hide project names unless you pass `--show-projects`, and `--project` shows one project. To keep a project's sessions out of the database, point `sources` at the folders you want. Claude Code keeps one folder per project under `~/.claude/projects`, so you can list all of them except one. Then delete the database so the old rows go, and run `agentfare ingest`. Codex CLI and Gemini CLI logs are not grouped by project, so this works for Claude Code only.

</details>

<details>
<summary>Where does AgentFare keep its data?</summary>

In `~/.agentfare`: the database `agentfare.db`, and the files `config.yaml` and `pricing.yaml` if you made them. `AGENTFARE_HOME` or `--home` moves the folder. The database holds counts and ids, never your prompts, replies or files ([Privacy](HOW-IT-WORKS.md#privacy)). A report is written where you tell it to (`-o`), or into the current folder as `agentfare-report-<week>.html`.

</details>

<details>
<summary>Does it send my data anywhere?</summary>

No. The only command that opens a connection is `agentfare prices --refresh`, and it only downloads the provider's pricing pages. A test fails if any other module can reach the network.

</details>

<details>
<summary>How do I uninstall it and delete my data?</summary>

Remove the program with the command that matches your install (`uv tool uninstall agentfare`, `pipx uninstall agentfare` or `pip uninstall agentfare`), then delete the data folder:

```sh
rm -r ~/.agentfare
```

If you installed tab completion with `agentfare --install-completion`, remove the line it added to your shell startup file and the completion script that line loads (for bash it is `~/.bash_completions/agentfare.sh`, and the command printed its path).

</details>

<details>
<summary>Why does advise suggest a model my agent cannot run?</summary>

`advise` compares prices, and by default it compares light and medium sessions with `gpt-6.1-sol`. Point `router.recommend` at a model your agent supports, for example `claude-sonnet-5-5` for Claude Code ([Configuration in 60 seconds](CONFIGURATION.md#configuration-in-60-seconds)).

</details>

If none of this helps, [open an issue](https://github.com/FernandoSLuz/agentfare/issues/new/choose) and paste `agentfare doctor --json` with your user name replaced. Never paste your logs.
