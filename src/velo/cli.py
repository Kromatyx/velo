import argparse
import logging

from .commands.alerts import alerts
from .commands.collect import collect
from .commands.dashboard import DashboardError, dashboard
from .commands.favorites import FavoritesError, favorites
from .commands.history import history
from .commands.init import init
from .commands.query import GROUPS, METRICS, query
from .commands.refresh import refresh
from .commands.station import station
from .commands.status import status
from .config import DEFAULT_CONFIG, ConfigError, load_config, validate_config
from .gbfs import GbfsError
from .log import setup_logging

logger = logging.getLogger(__name__)

# Erreurs « prévues » : un message clair suffit, sans trace d'exception
USER_ERRORS = (ConfigError, GbfsError, FavoritesError, DashboardError, OSError, ValueError)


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

    # Commandes collect, history et query
    parser_collect = commandes.add_parser(
        "collect", help="Enregistre l'état du réseau à intervalle régulier"
    )
    parser_collect.add_argument("--interval", type=int)
    collect_stop = parser_collect.add_mutually_exclusive_group()
    collect_stop.add_argument("--duration")
    collect_stop.add_argument("--until")
    collect_stop.add_argument("--once", action="store_true")

    parser_history = commandes.add_parser(
        "history", help="Affiche les périodes et relevés enregistrés"
    )
    parser_history.add_argument("--from", dest="from_value")
    parser_history.add_argument("--to", dest="to_value")

    parser_query = commandes.add_parser("query", help="Analyse l'historique enregistré")
    parser_query.add_argument("--metric", nargs="+", required=True, choices=METRICS)
    parser_query.add_argument("--date")
    parser_query.add_argument("--from", dest="from_value")
    parser_query.add_argument("--to", dest="to_value")
    parser_query.add_argument("--period", type=int, nargs="+", dest="period_numbers")
    parser_query.add_argument("--days")
    parser_query.add_argument("--hours")
    parser_query.add_argument("--station", dest="station_id")
    parser_query.add_argument("--by", choices=GROUPS)
    parser_query.add_argument("--top", type=int)

    args = parser.parse_args()

    # 1. Journalisation provisoire (valeurs par défaut) pour pouvoir signaler
    #    une configuration invalide ; 2. lecture et validation de config.yaml ;
    #    3. journalisation définitive avec le niveau et le dossier de l'utilisateur.
    setup_logging(DEFAULT_CONFIG)
    try:
        config = load_config()
        validate_config(config)
    except ConfigError as error:
        if args.commande == "init" and args.force:
            # init --force va justement remplacer la configuration invalide
            logger.warning("configuration invalide remplacée : %s", error)
            config = DEFAULT_CONFIG
        else:
            logger.error("configuration invalide : %s", error)
            logger.info("Corrigez config.yaml ou recréez-le avec « velo init --force ».")
            raise SystemExit(1) from None
    setup_logging(config)
    logger.debug("commande : %s", vars(args))

    try:
        run(parser, args)
    except SystemExit as exit_:
        # Une commande qui s'arrête avec SystemExit("message")
        if isinstance(exit_.code, str):
            logger.error(exit_.code)
            raise SystemExit(1) from None
        raise
    except USER_ERRORS as error:
        logger.error(error)
        raise SystemExit(1) from None
    except KeyboardInterrupt:
        logger.info("Interrompu.")
        raise SystemExit(130) from None
    except Exception:
        # Bug : message court à l'écran, trace complète dans velo.log
        logger.exception("erreur inattendue, détails dans le fichier de log")
        raise SystemExit(1) from None


def run(parser, args):
    """Lance la commande demandée ; les erreurs sont gérées par main()."""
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
        favorites(args.action, args.station_id)
    elif args.commande == "alerts":
        alerts(
            low_bikes=args.low_bikes,
            low_docks=args.low_docks,
        )
    elif args.commande == "dashboard":
        dashboard(refresh=args.refresh)
    elif args.commande == "collect":
        collect(
            interval=args.interval,
            duration=args.duration,
            until=args.until,
            once=args.once,
        )
    elif args.commande == "history":
        history(from_value=args.from_value, to_value=args.to_value)
    elif args.commande == "query":
        query(
            args.metric,
            date_value=args.date,
            from_value=args.from_value,
            to_value=args.to_value,
            period_numbers=args.period_numbers,
            days=args.days,
            hours=args.hours,
            station_id=args.station_id,
            by=args.by,
            top=args.top,
        )


if __name__ == "__main__":
    main()