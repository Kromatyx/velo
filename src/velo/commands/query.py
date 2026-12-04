import logging
import unicodedata
from collections import defaultdict
from datetime import date, datetime, time

from ..config import DEFAULT_CONFIG, load_config
from ..gbfs import load_stations
from ..history import StoredStatus, build_periods, load_snapshots

METRICS = ("avg_bikes", "avg_docks", "empty_rate", "full_rate")
GROUPS = ("station", "hour", "weekday", "day")
logger = logging.getLogger(__name__)


def _parse_bound(value: str, *, end: bool = False) -> datetime:
    try:
        if len(value) == 10:
            parsed = datetime.combine(
                date.fromisoformat(value),
                time.max if end else time.min,
            )
        else:
            parsed = datetime.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"date invalide : {value!r} (format ISO 8601 attendu)") from error
    return parsed.astimezone() if parsed.tzinfo is None else parsed


def _parse_days(value: str | None) -> set[int] | None:
    if value is None:
        return None
    normalized = (
        unicodedata.normalize("NFKD", value)
        .encode("ascii", "ignore")
        .decode()
        .lower()
        .replace(" ", "")
    )
    if normalized == "weekdays":
        return set(range(5))
    if normalized == "weekend":
        return {5, 6}
    names = {
        "mon": 0, "monday": 0, "lun": 0, "lundi": 0,
        "tue": 1, "tuesday": 1, "mar": 1, "mardi": 1,
        "wed": 2, "wednesday": 2, "mer": 2, "mercredi": 2,
        "thu": 3, "thursday": 3, "jeu": 3, "jeudi": 3,
        "fri": 4, "friday": 4, "ven": 4, "vendredi": 4,
        "sat": 5, "saturday": 5, "sam": 5, "samedi": 5,
        "sun": 6, "sunday": 6, "dim": 6, "dimanche": 6,
    }
    parts = normalized.split(",")
    if any(part not in names for part in parts):
        raise ValueError("--days doit être weekdays, weekend ou une liste de jours")
    return {names[part] for part in parts}


def _parse_hours(value: str | None) -> tuple[int, int] | None:
    if value is None:
        return None
    try:
        start, end = (int(part) for part in value.split("-", 1))
    except (ValueError, TypeError) as error:
        raise ValueError("--hours doit être une plage comme 7-9") from error
    if start < 0 or end > 24 or start >= end:
        raise ValueError("--hours doit respecter 0 <= début < fin <= 24")
    return start, end


def _station_names(config: dict) -> dict[str, str]:
    try:
        return {
            str(station["station_id"]): str(station.get("name", station["station_id"]))
            for station in load_stations(config)
        }
    except (OSError, ValueError, KeyError, TypeError) as error:
        logger.warning("Noms de stations indisponibles : %s", error)
        return {}


def _values(statuses: list[StoredStatus]) -> dict[str, float]:
    count = len(statuses)
    return {
        "avg_bikes": sum(status.bikes for status in statuses) / count,
        "avg_docks": sum(status.docks for status in statuses) / count,
        "empty_rate": sum(status.bikes == 0 for status in statuses) / count,
        "full_rate": sum(status.docks == 0 for status in statuses) / count,
    }


def run_query(
    metrics: list[str],
    *,
    date_value: str | None = None,
    from_value: str | None = None,
    to_value: str | None = None,
    period_numbers: list[int] | None = None,
    days: str | None = None,
    hours: str | None = None,
    station_id: str | None = None,
    by: str | None = None,
    top: int | None = None,
) -> tuple[list[dict], int, list[int], bool]:
    """Calcule les métriques sur les relevés correspondant aux filtres."""
    if not metrics or any(metric not in METRICS for metric in metrics):
        raise ValueError(f"--metric accepte : {', '.join(METRICS)}")
    if by is not None and by not in GROUPS:
        raise ValueError(f"--by accepte : {', '.join(GROUPS)}")
    if top is not None and top <= 0:
        raise ValueError("--top doit être strictement positif")
    if date_value is not None and (from_value is not None or to_value is not None):
        raise ValueError("--date ne peut pas être combiné avec --from ou --to")

    config = load_config()
    snapshots = load_snapshots(config)
    interval = config.get("collect", {}).get(
        "interval_seconds", DEFAULT_CONFIG["collect"]["interval_seconds"]
    )
    if isinstance(interval, bool) or not isinstance(interval, int) or interval < 60:
        raise ValueError("collect.interval_seconds doit être un entier d'au moins 60")
    periods = build_periods(snapshots, interval * 3)
    period_numbers_by_timestamp: dict[datetime, int] = {}
    period_index = 0
    for snapshot in snapshots:
        while (
            period_index + 1 < len(periods)
            and snapshot.timestamp > periods[period_index].end
        ):
            period_index += 1
        if periods:
            period_numbers_by_timestamp[snapshot.timestamp] = periods[period_index].number

    if date_value is not None:
        start = _parse_bound(date_value)
        end = _parse_bound(date_value, end=True)
    else:
        start = _parse_bound(from_value) if from_value else None
        end = _parse_bound(to_value, end=True) if to_value else None
    if start is not None and end is not None and start > end:
        raise ValueError("--from doit être antérieur ou égal à --to")

    requested_periods = set(period_numbers) if period_numbers else None
    available_periods = {period.number for period in periods}
    if requested_periods and not requested_periods.issubset(available_periods):
        shown = ", ".join(map(str, sorted(available_periods))) or "aucune"
        raise ValueError(f"période inconnue ; périodes disponibles : {shown}")

    selected_days = _parse_days(days)
    selected_hours = _parse_hours(hours)
    names = _station_names(config) if by == "station" else {}
    grouped: dict[str, list[tuple[datetime, StoredStatus]]] = defaultdict(list)
    used_periods: set[int] = set()

    for snapshot in snapshots:
        timestamp = snapshot.timestamp
        period_number = period_numbers_by_timestamp[timestamp]
        if start is not None and timestamp < start:
            continue
        if end is not None and timestamp > end:
            continue
        if requested_periods is not None and period_number not in requested_periods:
            continue
        if selected_days is not None and timestamp.weekday() not in selected_days:
            continue
        if selected_hours is not None and not (
            selected_hours[0] <= timestamp.hour < selected_hours[1]
        ):
            continue
        included = False
        for status in snapshot.statuses.values():
            if station_id is not None and status.station_id != station_id:
                continue
            if by == "station":
                key = status.station_id
            elif by == "hour":
                key = str(timestamp.hour)
            elif by == "weekday":
                key = timestamp.strftime("%A")
            elif by == "day":
                key = timestamp.date().isoformat()
            else:
                key = "all"
            grouped[key].append((timestamp, status))
            included = True
        if included:
            used_periods.add(period_number)

    if not grouped:
        available = ", ".join(
            f"{period.number}: {period.start:%Y-%m-%d %H:%M}–"
            f"{period.end:%Y-%m-%d %H:%M}"
            for period in periods
        ) or "aucune"
        raise ValueError(
            f"aucune donnée ne correspond à la sélection. Périodes disponibles : {available}"
        )

    weekday_labels = {
        "Monday": "lundi",
        "Tuesday": "mardi",
        "Wednesday": "mercredi",
        "Thursday": "jeudi",
        "Friday": "vendredi",
        "Saturday": "samedi",
        "Sunday": "dimanche",
    }
    results = []
    for key, entries in grouped.items():
        status_list = [status for _, status in entries]
        if by == "station":
            label = names.get(key, key)
        elif by == "hour":
            label = f"{int(key):02d} h"
        elif by == "weekday":
            label = weekday_labels.get(key, key)
        elif by == "day":
            label = key
        else:
            label = "Réseau"
        all_values = _values(status_list)
        results.append(
            {
                "group": key,
                "label": label,
                "values": {metric: all_values[metric] for metric in metrics},
                "count": len({timestamp for timestamp, _ in entries}),
            }
        )

    results.sort(key=lambda result: (-result["values"][metrics[0]], result["label"]))
    if top is not None:
        results = results[:top]
    snapshot_count = len({timestamp for entries in grouped.values() for timestamp, _ in entries})
    ordered_periods = sorted(used_periods)
    return results, snapshot_count, ordered_periods, len(ordered_periods) > 1


def query(
    metrics: list[str],
    *,
    date_value: str | None = None,
    from_value: str | None = None,
    to_value: str | None = None,
    period_numbers: list[int] | None = None,
    days: str | None = None,
    hours: str | None = None,
    station_id: str | None = None,
    by: str | None = None,
    top: int | None = None,
) -> None:
    """Affiche les résultats et le nombre de relevés utilisés."""
    results, snapshot_count, used_periods, has_gaps = run_query(
        metrics,
        date_value=date_value,
        from_value=from_value,
        to_value=to_value,
        period_numbers=period_numbers,
        days=days,
        hours=hours,
        station_id=station_id,
        by=by,
        top=top,
    )
    print(
        f"Données : périodes {', '.join(map(str, used_periods))} - "
        f"{snapshot_count} relevé(s)"
    )
    if has_gaps:
        print("Avertissement : la sélection comporte des interruptions.")
    print()
    header = f"{'Groupe':<28}" + "".join(f"{metric:>16}" for metric in metrics)
    print(f"{header}{'Relevés':>12}")
    for result in results:
        values = []
        for metric in metrics:
            value = result["values"][metric]
            values.append(
                f"{value * 100:.0f} %" if metric.endswith("_rate") else f"{value:.2f}"
            )
        formatted = "".join(f"{value:>16}" for value in values)
        print(f"{result['label']:<28}{formatted}{result['count']:>12}")
