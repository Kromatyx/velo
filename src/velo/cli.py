import requests

GBFS_URL = "https://media.ilevia.fr/opendata/gbfs.json"


def telecharger(url):
    reponse = requests.get(url, timeout=10)
    reponse.raise_for_status()
    return reponse.json()


def trouver_url(gbfs, nom):
    flux = gbfs["data"]
    langue = next(iter(flux.values()))
    for fichier in langue["feeds"]:
        if fichier["name"] == nom:
            return fichier["url"]
    raise ValueError(f"Fichier {nom} introuvable")


def main():
    gbfs = telecharger(GBFS_URL)
    url_status = trouver_url(gbfs, "station_status")
    status = telecharger(url_status)

    stations = status["data"]["stations"]
    velos = sum(s["num_bikes_available"] for s in stations)

    print(f"Nombre de stations : {len(stations)}")
    print(f"Vélos disponibles : {velos}")


if __name__ == "__main__":
    main()