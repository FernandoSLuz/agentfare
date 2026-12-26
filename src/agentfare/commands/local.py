"""`agentfare local`: local-model work ledger separated from paid API spend."""

from __future__ import annotations

from typing import Annotated, Optional

import typer

from ..local_ledger import build_local_ledger
from ..money import format_usd_compact
from ..render import (
    AgentOpt, JsonOpt, ProjectOpt, SinceOpt, UntilOpt, WeekOfOpt, WeekOpt,
    clean_errors, emit_json, print_period_note, print_title, resolve_filters, say, tokens,
)


def _fmt_duration(ms: int) -> str:
    if ms <= 0:
        return "0s"
    secs = ms / 1000.0
    if secs < 60:
        return f"{secs:.1f}s"
    mins, rem = divmod(int(round(secs)), 60)
    if mins < 60:
        return f"{mins}m {rem:02d}s"
    hrs, mins = divmod(mins, 60)
    return f"{hrs}h {mins:02d}m"


def _usd(cell: dict[str, int] | None) -> str:
    return format_usd_compact(cell["ucents"]) if cell is not None else "n/a"


def register(app: typer.Typer) -> None:
    @app.command("local")
    def local_cmd(
        ctx: typer.Context,
        week: WeekOpt = False,
        week_of: WeekOfOpt = None,
        since: SinceOpt = None,
        until: UntilOpt = None,
        project: ProjectOpt = None,
        agent: AgentOpt = None,
        reference_model: Annotated[Optional[str], typer.Option("--reference-model", help="Verified paid model used for equivalent API value.")] = None,
        as_json: JsonOpt = False,
    ) -> None:
        """Show local-model work separately from paid API spend."""
        st = ctx.obj
        with clean_errors():
            filters = resolve_filters(st.cfg, week=week, week_of=week_of, since=since, until=until, project=project, agent=agent)
            sessions = st.store().sessions(
                agent=filters.agent,
                project=filters.project,
                since=filters.period.since,
                until=filters.period.until,
            )
            payload = {**filters.as_json(), **build_local_ledger(sessions, st.cfg, st.table, reference_model=reference_model)}
            if as_json:
                emit_json(payload)
                return

            console = st.out
            print_title(console, f"Local work ledger: {filters.scope()}")
            print_period_note(console, filters)
            paid = payload["paid"]
            local = payload["local"]
            say(console, f"Paid spend:  {paid['sessions']} session(s), {tokens(paid['tokens']['total'])} tokens, {_usd(paid['cost'])}" + ("+" if paid["unpriced_tokens"] else ""))
            local_cost_str = _usd(local["cost"]) if local["cost"] is not None else local["cost_status"]
            equiv_str = (
                f"{_usd(local['equivalent_api_cost'])} (as {local['reference_model']})"
                if local["equivalent_api_cost"] is not None
                else local["equivalent_status"]
            )
            say(console, f"Local work:  {local['sessions']} session(s), {tokens(local['tokens']['total'])} tokens, {_fmt_duration(local['duration_ms'])}")
            say(console, f"  Declared local cost:  {local_cost_str}")
            say(console, f"  API-equivalent value: {equiv_str}")
            for row in local["by_model"]:
                rcost = _usd(row["cost"]) if row["cost"] is not None else row["cost_status"]
                say(console, f"  - {row['agent']}/{row['provider']}/{row['model']}: {row['sessions']} sess, {tokens(row['tokens']['total'])} tok, {_fmt_duration(row['duration_ms'])}, local={rcost}")
