import argparse

from .commands.init import init
from .commands.refresh import refresh
from .commands.station import station
from .commands.status import status
from .commands.alerts import alerts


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

    # Commande station
    parser_station = commandes.add_parser("station")
    actions = parser_station.add_subparsers(dest="action", required=True)

    parser_search = actions.add_parser("search")
    parser_search.add_argument("texte")

    actions.add_parser("list")

    # Commande alerts
    parser_alerts = commandes.add_parser(
        "alerts",
        help="Liste les stations en alerte",
    )
    parser_alerts.add_argument("--low-bikes", type=int, dest="low_bikes")
    parser_alerts.add_argument("--low-docks", type=int, dest="low_docks")

    args = parser.parse_args()

    if args.commande == "init":
        init(force=args.force)

    elif args.commande == "refresh":
        refresh()

    elif args.commande == "station":
        station(args.action, getattr(args, "texte", None))
    elif args.commande == "status":
        status()

    elif args.commande == "alerts":
        alerts(
            low_bikes=args.low_bikes,
            low_docks=args.low_docks,
        )


if __name__ == "__main__":
    main()