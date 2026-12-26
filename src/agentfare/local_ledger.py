"""Local-model work ledger: keep local usage separate from paid spend without calling it free."""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

from .config import Config, ConfigError
from .cost import usage_cost_ucents
from .db import StoredSession
from .models import Usage
from .money import UCENTS_PER_USD
from .pricing import PriceTable

_MS_PER_HOUR = Decimal(3_600_000)
_WATTS_PER_KW = Decimal(1000)


def _opt_decimal(value: Any, where: str) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ConfigError(f"{where} must be a number or null, got {value!r}")
    try:
        num = Decimal(str(value))
    except InvalidOperation as exc:
        raise ConfigError(f"{where} must be a number or null, got {value!r}") from exc
    if not num.is_finite() or num < 0:
        raise ConfigError(f"{where} must be a finite number >= 0, got {value!r}")
    return num


def _local_providers(cfg: Config) -> set[str]:
    node = cfg.data.get("local")
    raw = node.get("providers") if isinstance(node, dict) else None
    if not isinstance(raw, list):
        return set()
    return {str(p).strip().lower() for p in raw if isinstance(p, str) and p.strip()}


def is_local_provider(provider: str, local_providers: set[str]) -> bool:
    return bool(provider and provider.strip().lower() in local_providers)


def compute_local_cost_ucents(
    duration_ms: int,
    *,
    power_watts: Decimal | None,
    kwh_usd: Decimal | None,
    amortization_usd_per_hour: Decimal | None,
) -> tuple[int | None, str]:
    """Compute declared local energy + hardware amortization cost in micro-cents.

    Never reports unconfigured local work as free.
    """
    has_power = power_watts is not None
    has_kwh = kwh_usd is not None
    has_amort = amortization_usd_per_hour is not None
    if not has_power and not has_kwh and not has_amort:
        return None, "local cost not configured"
    if has_power != has_kwh and not has_amort:
        return None, "local cost incomplete (set both power_watts and kwh_usd)"
    if duration_ms <= 0:
        return None, "no response duration recorded"

    hours = Decimal(duration_ms) / _MS_PER_HOUR
    energy_per_hour = ((power_watts / _WATTS_PER_KW) * kwh_usd) if (has_power and has_kwh) else Decimal(0)
    amort_per_hour = amortization_usd_per_hour if has_amort else Decimal(0)
    total = hours * (energy_per_hour + amort_per_hour) * Decimal(UCENTS_PER_USD)
    return int(total.to_integral_value(rounding=ROUND_HALF_UP)), "configured"


def _money_or_none(ucents: int | None) -> dict[str, int] | None:
    if ucents is None:
        return None
    from .render import money_json
    return money_json(ucents)


def _tokens_dict(u: Usage) -> dict[str, int]:
    return {
        "input": u.input,
        "cache_read": u.cache_read,
        "cache_write": u.cache_write + u.cache_write_1h,
        "output": u.output,
        "total": u.total,
    }


def build_local_ledger(
    sessions: Iterable[StoredSession],
    cfg: Config,
    table: PriceTable,
    *,
    reference_model: str | None = None,
) -> dict[str, Any]:
    """Split sessions into paid spend and local-model work with optional API-equivalent pricing."""
    node = cfg.data.get("local") if isinstance(cfg.data.get("local"), dict) else {}
    providers = _local_providers(cfg)
    power_watts = _opt_decimal(node.get("power_watts"), "local.power_watts")
    kwh_usd = _opt_decimal(node.get("kwh_usd"), "local.kwh_usd")
    amort = _opt_decimal(node.get("amortization_usd_per_hour"), "local.amortization_usd_per_hour")
    raw_ref = reference_model if reference_model is not None else node.get("reference_model")
    ref_name = raw_ref.strip() if isinstance(raw_ref, str) and raw_ref.strip() else None
    ref_price = table.priced(ref_name) if ref_name else None

    paid_sessions: set[str] = set()
    paid_usage = Usage()
    paid_ucents = 0
    paid_unpriced = 0

    local_sessions: set[str] = set()
    local_usage = Usage()
    local_duration_ms = 0
    equiv_ucents = 0
    equiv_counted = False
    by_model: dict[tuple[str, str, str], dict[str, Any]] = {}

    for s in sessions:
        for (slot, model), u in s.effective_slots().items():
            prov = s.providers.get(model, "")
            if is_local_provider(prov, providers):
                dur = s.slot_durations_ms.get((slot, model), 0)
                local_sessions.add(s.key)
                local_usage = local_usage + u
                local_duration_ms += dur
                cell_equiv: int | None = None
                if ref_price is not None:
                    cell_equiv = usage_cost_ucents(u, ref_price.at(slot))
                    equiv_ucents += cell_equiv
                    equiv_counted = True
                mkey = (s.agent, prov, model)
                bucket = by_model.setdefault(
                    mkey,
                    {"agent": s.agent, "provider": prov, "model": model, "sessions": set(), "usage": Usage(), "duration_ms": 0, "equiv_ucents": 0},
                )
                bucket["sessions"].add(s.key)
                bucket["usage"] = bucket["usage"] + u
                bucket["duration_ms"] += dur
                if cell_equiv is not None:
                    bucket["equiv_ucents"] += cell_equiv
            else:
                paid_sessions.add(s.key)
                paid_usage = paid_usage + u
                p = table.priced(model)
                if p is None:
                    paid_unpriced += u.total
                else:
                    paid_ucents += usage_cost_ucents(u, p.at(slot))

    local_cost_ucents, cost_status = compute_local_cost_ucents(
        local_duration_ms,
        power_watts=power_watts,
        kwh_usd=kwh_usd,
        amortization_usd_per_hour=amort,
    )
    equiv_status = (
        "priced"
        if equiv_counted
        else ("reference model not configured" if not ref_name else (f"reference model {ref_name} has no verified price" if ref_price is None else "no local usage"))
    )

    rows = []
    for bucket in sorted(by_model.values(), key=lambda b: (-b["usage"].total, b["provider"], b["model"])):
        row_cost, row_status = compute_local_cost_ucents(
            bucket["duration_ms"],
            power_watts=power_watts,
            kwh_usd=kwh_usd,
            amortization_usd_per_hour=amort,
        )
        rows.append(
            {
                "agent": bucket["agent"],
                "provider": bucket["provider"],
                "model": bucket["model"],
                "sessions": len(bucket["sessions"]),
                "tokens": _tokens_dict(bucket["usage"]),
                "duration_ms": bucket["duration_ms"],
                "equivalent_api_cost": _money_or_none(bucket["equiv_ucents"]) if ref_price is not None else None,
                "cost": _money_or_none(row_cost),
                "cost_status": row_status,
            }
        )

    return {
        "paid": {
            "sessions": len(paid_sessions),
            "tokens": _tokens_dict(paid_usage),
            "cost": _money_or_none(paid_ucents),
            "unpriced_tokens": paid_unpriced,
        },
        "local": {
            "sessions": len(local_sessions),
            "tokens": _tokens_dict(local_usage),
            "duration_ms": local_duration_ms,
            "reference_model": ref_price.model if ref_price is not None else ref_name,
            "equivalent_api_cost": _money_or_none(equiv_ucents) if equiv_counted else None,
            "equivalent_status": equiv_status,
            "cost": _money_or_none(local_cost_ucents),
            "cost_status": cost_status,
            "providers": sorted(providers),
            "by_model": rows,
        },
    }
