import re

from ..gbfs import GbfsError, load_stations


def lire_stations():
    try:
        return load_stations()
    except GbfsError as error:
        raise SystemExit(f"Erreur : {error}") from error

def afficher(stations):
    """Affiche les stations triées par nom."""
    print("ID     Station")
    for s in sorted(stations, key=lambda s: s["name"]):
        print(f"{s['station_id']:<6} {s['name']}")


def station(action, texte=None):
    """Commande `velo station list` ou `velo station search <texte>`."""
    stations = lire_stations()

    if action == "list":
        afficher(stations)

    elif action == "search":
        try:
            motif = re.compile(texte, re.IGNORECASE)
        except re.error:
            raise SystemExit(f"Erreur : expression régulière invalide : {texte}")

        trouvees = [s for s in stations if motif.search(s["name"])]

        if trouvees:
            afficher(trouvees)
        else:
            print(f"Aucune station ne correspond à « {texte} ».")