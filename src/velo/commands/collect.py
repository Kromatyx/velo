import csv
import logging
import re
import time
from datetime import datetime

import requests

from ..config import DEFAULT_CONFIG, load_config
from ..gbfs import download_station_status
from ..history import CSV_COLUMNS, get_history_dir, load_snapshots

logger = logging.getLogger(__name__)
_DURATION_PART = re.compile(r"(\d+)([hms])")


def parse_duration(value: str) -> int:
    """Convertit une durée en secondes ; accepte 3h, 15m30s et les secondes seules."""
    if value.isdecimal():
        seconds = int(value)
    else:
        parts = list(_DURATION_PART.finditer(value))
        if not parts or "".join(part.group(0) for part in parts) != value:
            raise ValueError("durée invalide (exemples : 30s, 15m, 3h)")
        units = {"h": 3600, "m": 60, "s": 1}
        seconds = sum(int(part.group(1)) * units[part.group(2)] for part in parts)
    if seconds <= 0:
        raise ValueError("la durée doit être strictement positive")
    return seconds


def _validate_snapshot(payload: dict) -> tuple[datetime, list[dict]]:
    if not isinstance(payload, dict):
        raise ValueError("réponse station_status invalide")
    timestamp = payload.get("last_updated")
    if (
        isinstance(timestamp, bool)
        or not isinstance(timestamp, (int, float))
        or timestamp <= 0
    ):
        raise ValueError("date last_updated invalide dans station_status")
    data = payload.get("data")
    statuses = data.get("stations") if isinstance(data, dict) else None
    if not isinstance(statuses, list) or not statuses:
        raise ValueError("liste des stations absente ou vide dans station_status")

    for status in statuses:
        if not isinstance(status, dict) or not status.get("station_id"):
            raise ValueError("station_id absent dans station_status")
        for field in ("num_bikes_available", "num_docks_available"):
            value = status.get(field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{field} invalide dans station_status")
        for field in ("is_installed", "is_renting", "is_returning"):
            if not isinstance(status.get(field), bool):
                raise ValueError(f"{field} invalide dans station_status")
        reported = status.get("last_reported")
        if reported is not None and (
            isinstance(reported, bool) or not isinstance(reported, (int, float))
        ):
            raise ValueError("last_reported invalide dans station_status")
    return datetime.fromtimestamp(timestamp).astimezone(), statuses


def _append_snapshot(config: dict, timestamp: datetime, statuses: list[dict]) -> None:
    history_dir = get_history_dir(config)
    history_dir.mkdir(parents=True, exist_ok=True)
    path = history_dir / f"{timestamp:%Y-%m-%d}.csv"
    write_header = not path.exists() or path.stat().st_size == 0

    with path.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
        if write_header:
            writer.writeheader()
        for status in statuses:
            reported = status.get("last_reported")
            reported_at = (
                datetime.fromtimestamp(reported).astimezone().isoformat()
                if reported is not None
                else ""
            )
            writer.writerow(
                {
                    "timestamp": timestamp.isoformat(),
                    "station_id": str(status["station_id"]),
                    "bikes": status["num_bikes_available"],
                    "docks": status["num_docks_available"],
                    "is_installed": str(status["is_installed"]).lower(),
                    "is_renting": str(status["is_renting"]).lower(),
                    "is_returning": str(status["is_returning"]).lower(),
                    "last_reported": reported_at,
                }
            )


def collect(
    interval: int | None = None,
    duration: str | None = None,
    until: str | None = None,
    once: bool = False,
) -> None:
    """Enregistre régulièrement l'état de toutes les stations."""
    config = load_config()
    if interval is None:
        interval = config.get("collect", {}).get(
            "interval_seconds", DEFAULT_CONFIG["collect"]["interval_seconds"]
        )
    if isinstance(interval, bool) or not isinstance(interval, int) or interval < 60:
        raise ValueError("collect.interval_seconds doit être un entier d'au moins 60")
    if sum((duration is not None, until is not None, once)) > 1:
        raise ValueError("--duration, --until et --once ne peuvent pas être combinés")

    duration_seconds = parse_duration(duration) if duration is not None else None
    stop_at = None
    if until is not None:
        try:
            stop_at = datetime.strptime(until, "%Y-%m-%d %H:%M").astimezone()
        except ValueError as error:
            raise ValueError("--until doit respecter le format AAAA-MM-JJ HH:MM") from error
        if stop_at <= datetime.now().astimezone():
            raise ValueError("--until doit être une date future")

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    started_at = time.monotonic()
    existing_snapshots = load_snapshots(config)
    previous_timestamp = (
        existing_snapshots[-1].timestamp if existing_snapshots else None
    )
    recorded: list[datetime] = []

    try:
        while True:
            if duration_seconds is not None and time.monotonic() - started_at >= duration_seconds:
                break
            if stop_at is not None and datetime.now().astimezone() >= stop_at:
                break

            try:
                timestamp, statuses = _validate_snapshot(download_station_status(config))
            except (
                OverflowError,
                requests.RequestException,
                ValueError,
                KeyError,
                TypeError,
            ) as error:
                logger.error("Échec du relevé ; nouvelle tentative : %s", error)
                if once:
                    time.sleep(interval)
                    continue
                timestamp = None
                statuses = []

            if timestamp is not None:
                if timestamp != previous_timestamp:
                    _append_snapshot(config, timestamp, statuses)
                    previous_timestamp = timestamp
                    recorded.append(timestamp)
                    logger.info(
                        "Relevé du %s enregistré (%d stations)",
                        timestamp.isoformat(timespec="seconds"),
                        len(statuses),
                    )
                else:
                    logger.info("Relevé ignoré : last_updated est inchangé.")

            if once and timestamp is not None:
                break

            remaining = interval
            if duration_seconds is not None:
                remaining = min(
                    remaining,
                    max(0, duration_seconds - (time.monotonic() - started_at)),
                )
            if stop_at is not None:
                remaining = min(
                    remaining,
                    max(0, (stop_at - datetime.now().astimezone()).total_seconds()),
                )
            if remaining <= 0:
                break
            time.sleep(remaining)
    except KeyboardInterrupt:
        logger.info("Collecte interrompue.")

    if recorded:
        print(
            f"Collecte terminée : {len(recorded)} relevé(s), "
            f"du {min(recorded):%d/%m/%Y %H:%M:%S} "
            f"au {max(recorded):%d/%m/%Y %H:%M:%S}."
        )
    else:
        print("Collecte terminée : aucun nouveau relevé enregistré.")
