"""Lecture, validation et segmentation des relevés CSV."""

import csv
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .gbfs import get_network_dir
from .models import Period

CSV_COLUMNS = (
    "timestamp",
    "station_id",
    "bikes",
    "docks",
    "is_installed",
    "is_renting",
    "is_returning",
    "last_reported",
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StoredStatus:
    station_id: str
    bikes: int
    docks: int
    is_installed: bool
    is_renting: bool
    is_returning: bool
    last_reported: datetime | None


@dataclass(frozen=True)
class StoredSnapshot:
    timestamp: datetime
    statuses: dict[str, StoredStatus]


def get_history_dir(config: dict) -> Path:
    """Renvoie le dossier d'historique du réseau configuré."""
    return get_network_dir(config) / "history"


def parse_iso_datetime(value: str) -> datetime:
    """Parse une date ISO 8601 ; une date sans fuseau est interprétée en heure locale."""
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.astimezone()
    return parsed


def _parse_bool(value: str) -> bool:
    if value.lower() == "true":
        return True
    if value.lower() == "false":
        return False
    raise ValueError(f"booléen invalide : {value!r}")


def _parse_row(row: dict[str, str | None]) -> tuple[datetime, StoredStatus]:
    timestamp_value = row["timestamp"]
    station_id = row["station_id"]
    if not timestamp_value or not station_id:
        raise ValueError("timestamp ou station_id absent")

    bikes = int(row["bikes"] or "")
    docks = int(row["docks"] or "")
    if bikes < 0 or docks < 0:
        raise ValueError("nombre de vélos ou de places négatif")

    reported_value = row.get("last_reported")
    reported = parse_iso_datetime(reported_value) if reported_value else None
    return parse_iso_datetime(timestamp_value), StoredStatus(
        station_id=station_id,
        bikes=bikes,
        docks=docks,
        is_installed=_parse_bool(row["is_installed"] or ""),
        is_renting=_parse_bool(row["is_renting"] or ""),
        is_returning=_parse_bool(row["is_returning"] or ""),
        last_reported=reported,
    )


def load_snapshots(config: dict) -> list[StoredSnapshot]:
    """Charge les CSV quotidiens ; les lignes mal formées sont ignorées avec avertissement."""
    history_dir = get_history_dir(config)
    snapshots: dict[datetime, dict[str, StoredStatus]] = {}
    if not history_dir.exists():
        return []

    for path in sorted(history_dir.glob("*.csv")):
        try:
            with path.open("r", encoding="utf-8", newline="") as file:
                reader = csv.DictReader(file)
                if reader.fieldnames is None or not set(CSV_COLUMNS).issubset(
                    reader.fieldnames
                ):
                    logger.warning("En-tête CSV invalide dans %s", path)
                    continue
                for line_number, row in enumerate(reader, start=2):
                    try:
                        timestamp, status = _parse_row(row)
                    except (KeyError, TypeError, ValueError) as error:
                        logger.warning(
                            "Ligne invalide ignorée (%s:%d) : %s",
                            path,
                            line_number,
                            error,
                        )
                        continue
                    snapshots.setdefault(timestamp, {})[status.station_id] = status
        except (OSError, csv.Error, UnicodeDecodeError) as error:
            logger.warning("Impossible de lire %s : %s", path, error)

    return [
        StoredSnapshot(timestamp, snapshots[timestamp])
        for timestamp in sorted(snapshots)
    ]


def build_periods(
    snapshots: list[StoredSnapshot], gap_threshold_seconds: int
) -> list[Period]:
    """Sépare les relevés quand l'écart atteint le seuil d'interruption."""
    if not snapshots:
        return []

    groups: list[list[StoredSnapshot]] = [[snapshots[0]]]
    for snapshot in snapshots[1:]:
        gap = (snapshot.timestamp - groups[-1][-1].timestamp).total_seconds()
        if gap < gap_threshold_seconds:
            groups[-1].append(snapshot)
        else:
            groups.append([snapshot])

    return [
        Period(
            number=number,
            start=group[0].timestamp,
            end=group[-1].timestamp,
            count=len(group),
        )
        for number, group in enumerate(groups, start=1)
    ]
