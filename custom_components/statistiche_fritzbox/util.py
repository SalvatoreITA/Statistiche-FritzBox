"""Funzioni pure (nessuna dipendenza da Home Assistant)."""

from __future__ import annotations

# unità sorgente -> fattore per ottenere Mbit/s
_TO_MBIT: dict[str, float] = {
    "bit/s": 1e-6,
    "kbit/s": 1e-3,
    "Mbit/s": 1.0,
    "Gbit/s": 1e3,
    "B/s": 8e-6,
    "kB/s": 8e-3,
    "MB/s": 8.0,
    "GB/s": 8e3,
    "KiB/s": 8 * 1024 / 1e6,
    "MiB/s": 8 * 1024 * 1024 / 1e6,
}

_INVALID = {"", "unknown", "unavailable", "none", "None"}


def to_float(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def to_mbit(value, unit: str | None, default_unit: str) -> float | None:
    """Converte una velocità in Mbit/s partendo dall'unità della sorgente.

    L'integrazione FRITZ! espone il traffico in kB/s e la portante in kbit/s,
    ma l'utente può aver cambiato l'unità dalla UI: si usa quella reale.
    """
    number = to_float(value)
    if number is None:
        return None
    factor = _TO_MBIT.get(unit or default_unit, _TO_MBIT[default_unit])
    return round(number * factor, 2)


def valid_ip(value) -> str | None:
    """Restituisce l'IP solo se è un valore reale."""
    if value is None:
        return None
    text = str(value).strip()
    if text in _INVALID or text == "0.0.0.0":
        return None
    return text


def format_duration(seconds: float | None) -> str | None:
    """'45 sec' / '3 min' / '2h 3m' / '1d 2h 3m'."""
    if seconds is None:
        return None
    seconds = max(0, int(seconds))
    if seconds < 60:
        return f"{seconds} sec"
    total_min = seconds // 60
    days, rem = divmod(total_min, 1440)
    hours, minutes = divmod(rem, 60)
    if days:
        return f"{days}d {hours}h {minutes}m"
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes} min"
