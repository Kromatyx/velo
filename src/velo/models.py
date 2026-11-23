"""Objets manipulés par tout l'outil"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta



@dataclass(frozen=True)
class Station:
    """Une station du réseau."""

    station_id: str
    name: str
    lat: float
    lon: float
    capacity: int | None = None


@dataclass(frozen=True)
class StationStatus:
    """L'état d'une station à un instant donné. """

    station_id: str
    bikes: int  # vélos disponibles
    docks: int  # places libres
    is_installed: bool
    is_renting: bool
    is_returning: bool
    last_reported: datetime


@dataclass(frozen=True)
class Snapshot:
    """Un relevé : l'état de toutes les stations à un instant."""

    timestamp: datetime  # last_updated du flux station_status
    statuses: list[StationStatus]

    def by_id(self) -> dict[str, StationStatus]:
        """Renvoie les états indexés par station_id (pratique pour les jointures)."""
        return {s.station_id: s for s in self.statuses}





@dataclass(frozen=True)
class Row:
    """un état de station à un relevé."""

    timestamp: datetime  # date du relevé (colonne timestamp)
    status: StationStatus


@dataclass(frozen=True)
class Period:
    """Une suite de relevés sans interruption (velo history)."""

    number: int  # numérotée de la plus ancienne (1) à la plus récente
    start: datetime
    end: datetime
    count: int  # nombre de relevés (pas de lignes)

    @property
    def duration(self) -> timedelta:
        """Durée de la période."""
        return self.end - self.start





@dataclass(frozen=True)
class NetworkSummary:
    """Résumé affiché par `velo status`."""

    network_name: str
    timestamp: datetime
    stations_total: int
    in_service: int
    out_of_service: int
    empty: int
    full: int
    bikes: int
    docks: int
    fill_rate: float  # entre 0 et 1 (0.31 = 31 %)


@dataclass(frozen=True)
class Alerts:
    """Stations à signaler, classées par type (velo alerts).
    """

    timestamp: datetime
    out_of_service: list[Station] = field(default_factory=list)
    empty: list[tuple[Station, StationStatus]] = field(default_factory=list)
    full: list[tuple[Station, StationStatus]] = field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        """Vrai s'il n'y a aucune alerte."""
        return not (self.out_of_service or self.empty or self.full)



@dataclass(frozen=True)
class QueryFilters:
    """Sélection des relevés demandée à velo query.
    """

    start: datetime | None = None  # --date, --from
    end: datetime | None = None  # --date, --to
    periods: list[int] | None = None  # --period N [N ...]
    weekdays: set[int] | None = None  # --days : 0 = lundi ... 6 = dimanche
    hours: tuple[int, int] | None = None  # --hours 7-9 -> (7, 9)
    station_id: str | None = None  # --station


@dataclass(frozen=True)
class QueryResultRow:
    """Une ligne du résultat d'une requête (un groupe)."""

    group: str  # "61", "8", "lundi", "2026-11-18"... ou "tout" si pas de --by
    label: str  # texte à afficher (ex. "Gambetta" pour une station)
    values: dict[str, float]  # {"empty_rate": 0.72, "avg_bikes": 1.4}
    count: int  # nombre de relevés utilisés pour ce groupe


@dataclass(frozen=True)
class QueryResult:
    """Résultat complet d'une requête (sans aucun affichage)."""

    metrics: list[str]
    group_by: str | None
    rows: list[QueryResultRow]
    snapshots_used: int  # nombre de relevés utilisés (toujours affiché)
    periods_used: list[int]  # numéros des périodes concernées
    has_gaps: bool  # la sélection comporte des interruptions -> avertissement