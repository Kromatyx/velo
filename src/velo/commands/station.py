import json
import re
from pathlib import Path
from ..config import load_config


def lire_stations():
    fichier = Path(load_config()["data"]["folder"]) / "vlille" / "station_information.json"

    if not fichier.exists():
        raise SystemExit("Erreur : stations introuvables. Lancez 'velo refresh'.")

    with open(fichier, "r", encoding="utf-8") as file:
        donnees = json.load(file)

    return donnees["data"]["stations"]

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