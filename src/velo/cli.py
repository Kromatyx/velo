import argparse

from .commands.init import init
from .commands.refresh import refresh


def main():
    parser = argparse.ArgumentParser(
        prog="velo",
        description="Gestion des données V'Lille"
    )

    commandes = parser.add_subparsers(dest="commande", required=True)

    # Commande init
    parser_init = commandes.add_parser("init")
    parser_init.add_argument("--force", action="store_true")

    # Commande refresh
    commandes.add_parser("refresh")

    args = parser.parse_args()

    if args.commande == "init":
        init(force=args.force)

    elif args.commande == "refresh":
        refresh()


if __name__ == "__main__":
    main()