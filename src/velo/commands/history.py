from datetime import date, datetime

from ..config import DEFAULT_CONFIG, load_config
from ..history import StoredSnapshot, build_periods, load_snapshots
from ..models import Period


def _parse_date(value: str, option: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"{option} doit être au format AAAA-MM-JJ") from error


def get_history(
    config: dict, from_date: date | None = None, to_date: date | None = None
) -> tuple[list[StoredSnapshot], list[Period]]:
    """Charge les relevés inclus dans les bornes et calcule les périodes."""
    snapshots = [
        snapshot
        for snapshot in load_snapshots(config)
        if (from_date is None or snapshot.timestamp.date() >= from_date)
        and (to_date is None or snapshot.timestamp.date() <= to_date)
    ]
    interval = config.get("collect", {}).get(
        "interval_seconds", DEFAULT_CONFIG["collect"]["interval_seconds"]
    )
    if isinstance(interval, bool) or not isinstance(interval, int) or interval < 60:
        raise ValueError("collect.interval_seconds doit être un entier d'au moins 60")
    return snapshots, build_periods(snapshots, interval * 3)


def history(from_value: str | None = None, to_value: str | None = None) -> None:
    """Affiche les périodes et le nombre de relevés enregistrés."""
    config = load_config()
    from_date = _parse_date(from_value, "--from") if from_value else None
    to_date = _parse_date(to_value, "--to") if to_value else None
    if from_date is not None and to_date is not None and from_date > to_date:
        raise ValueError("--from doit être antérieur ou égal à --to")

    snapshots, periods = get_history(config, from_date, to_date)
    if not snapshots:
        print("Aucun historique. Lancez « velo collect » pour enregistrer des relevés.")
        return

    print(
        f"Historique {config['network']['name']} : {len(periods)} période(s), "
        f"{len(snapshots)} relevé(s)"
    )
    print()
    print(f"{'#':<4}{'Début':<22}{'Fin':<22}{'Durée':<14}Relevés")
    for period in periods:
        minutes = int(period.duration.total_seconds() // 60)
        hours, remainder = divmod(minutes, 60)
        duration = f"{hours} h {remainder:02d}" if hours else f"{remainder} min"
        print(
            f"{period.number:<4}{period.start:%d/%m/%Y %H:%M}{'':2}"
            f"{period.end:%d/%m/%Y %H:%M}{'':2}{duration:<14}{period.count}"
        )
