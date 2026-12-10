import datetime as dt
import time

import requests
from rich import box
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from ..config import DEFAULT_CONFIG, load_config
from ..gbfs import GbfsError, download_station_status, load_stations
from .alerts import calculate_alerts
from .favorites import FavoritesError, _load_favorites

# Les fonctions panels permettent de créer des panneaux Rich pour le tableau de bord, et render affiche le tableau de bord complet.
# Le reste des fonctions sont des fonctions utilitaires pour calculer les statistiques, gérer les favoris et les alertes, et gérer le rafraîchissement du tableau de bord.

class DashboardError(ValueError):
    """Erreur lisible par l'utilisateur lors du démarrage du tableau de bord."""


def _is_operational(status):
    return (
        status.get("is_installed") is True
        and status.get("is_renting") is True
        and status.get("is_returning") is True
    )


def _calculate_statistics(stations, payload):
    try:
        statuses = payload["data"]["stations"]
        timestamp = payload["last_updated"]
    except (KeyError, TypeError) as error:
        raise ValueError("réponse station_status invalide") from error

    if not isinstance(statuses, list):
        raise ValueError("réponse station_status invalide")
    if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)):
        raise ValueError("date last_updated invalide dans station_status")

    operational = [status for status in statuses if _is_operational(status)]
    capacity = sum(
        station.get("capacity", 0)
        for station in stations
        if isinstance(station.get("capacity"), int)
        and not isinstance(station.get("capacity"), bool)
    )
    bikes = sum(status.get("num_bikes_available", 0) for status in operational)
    docks = sum(status.get("num_docks_available", 0) for status in operational)
    return {
        "timestamp": dt.datetime.fromtimestamp(timestamp).astimezone(),
        "stations_total": len(stations),
        "in_service": len(operational),
        "out_of_service": len(stations) - len(operational),
        "empty": sum(status.get("num_bikes_available") == 0 for status in operational),
        "full": sum(status.get("num_docks_available") == 0 for status in operational),
        "bikes": bikes,
        "docks": docks,
        "fill_rate": bikes / capacity if capacity else 0,
    }


def _favorite_rows(stations, payload, previous):
    favorites = _load_favorites()
    station_names = {
        str(station["station_id"]): str(station.get("name", "Station inconnue"))
        for station in stations
        if "station_id" in station
    }
    status_by_id = {
        str(status["station_id"]): status
        for status in payload["data"]["stations"]
        if "station_id" in status
    }

    rows = []
    current = {}
    for station_id in favorites:
        status = status_by_id.get(station_id)
        bikes = status.get("num_bikes_available") if status else None
        docks = status.get("num_docks_available") if status else None
        bike_delta = None
        dock_delta = None
        if station_id in previous and isinstance(bikes, int) and isinstance(docks, int):
            bike_delta = bikes - previous[station_id][0]
            dock_delta = docks - previous[station_id][1]
        if isinstance(bikes, int) and isinstance(docks, int):
            current[station_id] = (bikes, docks)
        rows.append({
            "id": station_id,
            "name": station_names.get(station_id, "Station inconnue"),
            "bikes": bikes,
            "docks": docks,
            "bike_delta": bike_delta,
            "dock_delta": dock_delta,
        })
    return rows, current


def _format_count(value, delta):
    if value is None:
        return "indisponible"
    if delta is None:
        return str(value)
    return f"{value} ({delta:+d})"


def _statistics_panel(statistics):
    table = Table(box=box.SIMPLE_HEAD, expand=True, show_header=True)
    table.add_column("Indicateur", style="cyan")
    table.add_column("Valeur", justify="right", style="bold")
    table.add_row(
        "Stations en service",
        f"{statistics['in_service']} / {statistics['stations_total']}",
    )
    table.add_row("Stations hors service", str(statistics["out_of_service"]))
    table.add_row("Stations vides", str(statistics["empty"]))
    table.add_row("Stations pleines", str(statistics["full"]))
    table.add_row("Vélos disponibles", str(statistics["bikes"]))
    table.add_row("Places libres", str(statistics["docks"]))
    table.add_row("Taux de remplissage", f"{round(statistics['fill_rate'] * 100)} %")
    return Panel(table, title="[bold]Réseau[/bold]", border_style="blue")


def _favorites_panel(favorites):
    if not favorites:
        content = Text("Aucun favori. Ajoutez-en avec : velo favorites add <id>", style="dim")
        return Panel(content, title="[bold]Favoris[/bold]", border_style="cyan")

    table = Table(box=box.SIMPLE_HEAD, expand=True)
    table.add_column("ID", justify="right", style="dim")
    table.add_column("Station", style="cyan")
    table.add_column("Vélos disponibles", justify="right")
    table.add_column("Places libres", justify="right")
    for row in favorites:
        table.add_row(
            row["id"],
            row["name"],
            _format_count(row["bikes"], row["bike_delta"]),
            _format_count(row["docks"], row["dock_delta"]),
        )

    note = Text("Évolution depuis la dernière actualisation entre parenthèses.", style="dim")
    return Panel(
        Group(table, note),
        title="[bold]Favoris[/bold]",
        border_style="cyan",
    )


def _alerts_panel(alerts):
    if alerts is None:
        return Panel(
            Text("En attente des données…", style="dim"),
            title="[bold]Alertes[/bold]",
            border_style="yellow",
        )
    if alerts.is_empty:
        return Panel(
            Text("Aucune alerte.", style="green"),
            title="[bold]Alertes[/bold]",
            border_style="green",
        )

    table = Table(box=box.SIMPLE_HEAD, expand=True)
    table.add_column("Type", style="bold", no_wrap=True)
    table.add_column("Station")
    table.add_column("Disponibilité", justify="right")
    for station in alerts.out_of_service:
        table.add_row("Hors service", station.name, "—", style="red")
    for station, status in alerts.empty:
        table.add_row(
            "Vide ou presque",
            station.name,
            f"{status.bikes} vélo(s)",
            style="yellow",
        )
    for station, status in alerts.full:
        table.add_row(
            "Pleine ou presque",
            station.name,
            f"{status.docks} place(s) libre(s)",
            style="magenta",
        )
    return Panel(table, title="[bold]Alertes[/bold]", border_style="red")


def render_dashboard(config, statistics, favorites, alerts, countdown, warning=None):
    header = Text()
    header.append(f"{config['network']['name']}", style="bold cyan")
    if statistics is not None:
        minutes, seconds = divmod(countdown, 60)
        header.append(
            f"  •  données du {statistics['timestamp']:%d/%m/%Y à %H:%M}"
            f"  •  prochaine actualisation dans {minutes:02d}:{seconds:02d}",
            style="white",
        )
    header_panel = Panel(
        header,
        title="[bold]Tableau de bord vélo[/bold]",
        subtitle="[dim]Ctrl+C pour quitter[/dim]",
        border_style="bright_blue",
        box=box.DOUBLE,
    )

    panels = [header_panel]
    if warning:
        panels.append(
            Panel(
                Text(warning, style="bold yellow"),
                title="[bold yellow]Avertissement[/bold yellow]",
                border_style="yellow",
            )
        )
    if statistics is None:
        panels.append(
            Panel(
                Text("En attente de la première actualisation…", style="dim"),
                title="[bold]Réseau[/bold]",
                border_style="blue",
            )
        )
    else:
        panels.append(_statistics_panel(statistics))
        panels.append(_favorites_panel(favorites))
    panels.append(_alerts_panel(alerts))
    return Group(*panels)


def _wait_for_refresh(console, refresh):
    if not console.is_terminal:
        time.sleep(refresh)
        return

    label = "Prochaine actualisation dans 00:00"
    for seconds_left in range(refresh, 0, -1):
        minutes, seconds = divmod(seconds_left, 60)
        status = f"Prochaine actualisation dans {minutes:02d}:{seconds:02d}"
        console.file.write(f"\r{status:<{len(label)}}")
        console.file.flush()
        time.sleep(1)
    console.file.write("\r" + " " * len(label) + "\r\n")
    console.file.flush()


def dashboard(refresh=None):
    try:
        config = load_config()
        network_name = config["network"]["name"]
        if refresh is None:
            refresh = config.get("dashboard", {}).get(
                "refresh_seconds",
                DEFAULT_CONFIG["dashboard"]["refresh_seconds"],
            )
    except (OSError, KeyError, TypeError, AttributeError) as error:
        raise DashboardError(f"configuration invalide : {error}") from error

    if not isinstance(network_name, str) or not network_name.strip():
        raise DashboardError("network.name ne peut pas être vide")
    if isinstance(refresh, bool) or not isinstance(refresh, int) or refresh < 60:
        raise DashboardError("l'intervalle de rafraîchissement doit être supérieur ou égal à 60 secondes")

    previous_favorites = {}
    last_data = None
    console = Console()
    try:
        while True:
            warning = None
            try:
                stations = load_stations(config)
                payload = download_station_status(config)
                statistics = _calculate_statistics(stations, payload)
                favorites, current_favorites = _favorite_rows(
                    stations, payload, previous_favorites
                )
                thresholds = config.get("alerts", {})
                low_bikes = thresholds.get(
                    "low_bikes", DEFAULT_CONFIG["alerts"]["low_bikes"]
                )
                low_docks = thresholds.get(
                    "low_docks", DEFAULT_CONFIG["alerts"]["low_docks"]
                )
                if (
                    isinstance(low_bikes, bool)
                    or not isinstance(low_bikes, int)
                    or low_bikes < 0
                    or isinstance(low_docks, bool)
                    or not isinstance(low_docks, int)
                    or low_docks < 0
                ):
                    raise DashboardError(
                        "les seuils d'alerte doivent être des entiers positifs"
                    )
                alerts = calculate_alerts(config, payload, low_bikes, low_docks)
                last_data = (statistics, favorites, alerts)
                previous_favorites = current_favorites
            except (
                OSError,
                OverflowError,
                requests.RequestException,
                GbfsError,
                FavoritesError,
                DashboardError,
                ValueError,
                KeyError,
                TypeError,
                AttributeError,
            ) as error:
                warning = f"actualisation impossible : {error}"

            if last_data is None:
                statistics, favorites, alerts = None, [], None
            else:
                statistics, favorites, alerts = last_data

            console.print(
                render_dashboard(
                    config,
                    statistics,
                    favorites,
                    alerts,
                    refresh,
                    warning,
                )
            )
            _wait_for_refresh(console, refresh)
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Tableau de bord fermé.[/bold yellow]")
