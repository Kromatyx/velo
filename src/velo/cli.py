import argparse

from .commands.init import init
from .commands.refresh import refresh
from .commands.status import status
from .commands.favorites import FavoritesError, favorites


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

    args = parser.parse_args()

    if args.commande == "init":
        init(force=args.force)

    elif args.commande == "refresh":
        refresh()

    elif args.commande == "status":
        status()

    elif args.commande == "favorites":
        if args.action is not None and args.station_id is None:
            parser.error(f"velo favorites {args.action} nécessite un identifiant de station")
        try:
            favorites(args.action, args.station_id)
        except FavoritesError as error:
            parser.error(str(error))


if __name__ == "__main__":
    main()