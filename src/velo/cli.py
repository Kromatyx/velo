import argparse

from .commands.init import init
from .commands.refresh import refresh
from .commands.station import station
from .commands.status import status
from .commands.favorites import FavoritesError, favorites
from .commands.alerts import alerts
from .commands.dashboard import DashboardError, dashboard


def main():
    parser = argparse.ArgumentParser(
        prog="velo",
        description="Gestion des données V'Lille"
    )

    commandes = parser.add_subparsers(dest="commande", required=True)

    # Commande init
    parser_init = commandes.add_parser("init", help="Initialise l'outil")
    parser_init.add_argument("--force", action="store_true")

    # Commande refresh
    commandes.add_parser("refresh", help="Met à jour les données")

    # Commande status
    commandes.add_parser("status", help="Affiche un résumé de l'état actuel du réseau")

    # Commande favorites
    parser_favorites = commandes.add_parser(
        "favorites", help="Affiche et gère les stations favorites"
    )
    parser_favorites.add_argument("action", nargs="?", choices=("add", "remove"))
    parser_favorites.add_argument("station_id", nargs="?")
    # Commande station
    parser_station = commandes.add_parser("station", help="Consulter les stations du réseau")
    actions = parser_station.add_subparsers(dest="action",required=True,title="actions",metavar="{search,list}")

    parser_search = actions.add_parser("search", help="Chercher une station par son nom (expression régulière)")
    parser_search.add_argument("texte", help="texte ou expression régulière à chercher (ex : gare, ^gare, \"gare|vauban\")")

    actions.add_parser("list", help="Lister toutes les stations avec leur identifiant")

    # Commande alerts
    parser_alerts = commandes.add_parser(
        "alerts",
        help="Liste les stations en alerte",
    )
    parser_alerts.add_argument("--low-bikes", type=int, dest="low_bikes")
    parser_alerts.add_argument("--low-docks", type=int, dest="low_docks")

    # Commande dashboard
    parser_dashboard = commandes.add_parser(
        "dashboard",
        help="Affiche le tableau de bord du réseau en temps réel",
    )
    parser_dashboard.add_argument(
        "--refresh",
        type=int,
        help="intervalle de rafraîchissement en secondes (minimum 60)",
    )

    args = parser.parse_args()

    if args.commande == "init":
        init(force=args.force)

    elif args.commande == "refresh":
        refresh()

    elif args.commande == "station":
        station(args.action, getattr(args, "texte", None))
    elif args.commande == "status":
        status()

    elif args.commande == "favorites":
        if args.action is not None and args.station_id is None:
            parser.error(f"velo favorites {args.action} nécessite un identifiant de station")
        try:
            favorites(args.action, args.station_id)
        except FavoritesError as error:
            parser.error(str(error))
    elif args.commande == "alerts":
        alerts(
            low_bikes=args.low_bikes,
            low_docks=args.low_docks,
        )
    elif args.commande == "dashboard":
        try:
            dashboard(refresh=args.refresh)
        except DashboardError as error:
            parser.error(str(error))


if __name__ == "__main__":
    main()