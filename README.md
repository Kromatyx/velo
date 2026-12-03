# 🚲 Vélo

**Vélo** est un outil en ligne de commande écrit en Python qui exploite les données ouvertes du réseau de vélos en libre-service **V'Lille** (Métropole Européenne de Lille / Ilévia).

Il permet de consulter l'état du réseau en temps réel, de suivre ses stations favorites, d'afficher un tableau de bord qui se met à jour en continu, puis d'**enregistrer et d'analyser l'historique** du réseau, que l'API ne publie pas.

> Projet final du module _Langage Interprété_ — ISEN Lille, 1ère année Cycle Ingénieur (2026–2027).
> Enseignant : Abderrahmane Kasmi.

> ⚠️ **Statut : en cours de développement.** Ce README présente le projet et son périmètre. Les sections marquées _(à compléter)_ seront renseignées au fil de l'implémentation.

---

## Sommaire

- [Contexte](#contexte)
- [Fonctionnalités](#fonctionnalités)
- [Installation](#installation)
- [Premiers pas](#premiers-pas)
- [Utilisation des commandes](#utilisation-des-commandes)
- [Configuration](#configuration)
- [Stockage des données](#stockage-des-données)
- [Choix de conception](#choix-de-conception)
- [Fonctionnalités avancées](#fonctionnalités-avancées)
- [Architecture du projet](#architecture-du-projet)
- [Développement et tests](#développement-et-tests)
- [Ressources](#ressources)
- [Équipe](#équipe)

---

## Contexte

La Métropole Européenne de Lille et Ilévia publient gratuitement, sans inscription, l'état en temps réel du réseau V'Lille : liste des stations, vélos disponibles, places libres, stations en service ou non. Les données suivent le standard ouvert **GBFS** (_General Bikeshare Feed Specification_), utilisé par des centaines de réseaux dans le monde.

Ces données ne décrivent que **l'instant présent**. Pour savoir si une station est souvent vide le matin, ou quelles stations posent régulièrement problème, il faut enregistrer soi-même l'évolution du réseau, puis l'analyser. C'est le rôle de Vélo.

## Fonctionnalités

| Commande         | Rôle                                                                              |
| ---------------- | --------------------------------------------------------------------------------- |
| `velo init`      | Prépare l'outil : configuration, dossier de données, premiers téléchargements     |
| `velo refresh`   | Met à jour les données qui changent rarement (stations, réseau, types de vélos)   |
| `velo status`    | Résumé de l'état du réseau en temps réel                                          |
| `velo station`   | Consulte, cherche ou liste les stations                                           |
| `velo favorites` | Affiche, ajoute et retire des stations favorites (10 maximum)                     |
| `velo alerts`    | Liste les stations vides, presque vides, pleines, presque pleines ou hors service |
| `velo dashboard` | Tableau de bord du réseau, mis à jour en temps réel                               |
| `velo collect`   | Enregistre l'état de toutes les stations à intervalle régulier                    |
| `velo history`   | Affiche les périodes et relevés enregistrés                                       |
| `velo query`     | Analyse l'historique enregistré                                                   |

## Installation

### 1. Installer uv

[uv](https://docs.astral.sh/uv/) gère le projet Python et l'installation de l'outil.

**Linux / macOS**

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Windows (PowerShell)**

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Récupérer le projet et installer la commande `velo`

```bash
git clone <url-du-depot>
cd velo
uv tool install .
```

La commande `velo` est ensuite disponible dans le terminal, comme n'importe quelle autre commande.

### 3. Pour le développement

```bash
uv sync
uv run velo --help
```

## Premiers pas

```bash
velo init        # crée la configuration, le dossier de données et télécharge les données de V'Lille
velo status      # état du réseau en temps réel
velo dashboard   # tableau de bord en direct (Ctrl+C pour quitter)
```

Pour constituer un historique :

```bash
velo collect --interval 120 --duration 3h   # un relevé toutes les 2 minutes pendant 3 heures
velo history                                # liste les périodes enregistrées
velo query --metric empty_rate --by station --top 5
```

## Utilisation des commandes

### `velo init [--force]`

À lancer une seule fois après l'installation. Crée `config.yaml` avec les valeurs par défaut (réseau V'Lille), crée le dossier de données et vérifie la connexion en téléchargeant `system_information`, `station_information` et `vehicle_types`. Une configuration existante n'est écrasée qu'avec `--force`. Si la connexion échoue, la configuration et les dossiers sont tout de même créés, avec un avertissement.

### `velo refresh`

Retélécharge les trois fichiers qui changent rarement (`system_information`, `station_information` et `vehicle_types`), les enregistre dans le dossier du réseau, puis affiche la date de mise à jour fournie par le flux `station_information` et le nombre de stations.

### `velo status`

Affiche le nom du réseau, la date des données, le nombre de stations (en service, hors service, vides, pleines), les vélos disponibles, les places libres et le taux de remplissage. L'état des stations est retéléchargé à chaque lancement. Un avertissement invite à lancer `velo refresh` si les fichiers statiques sont trop anciens.

```
$ velo status
V'Lille - données du 16/11/2026 à 12:05
Stations      en service 285 / 289   hors service 4
              vides 23               pleines 9
Vélos         disponibles 1284       places libres 2917
              taux de remplissage 31 %
```

### `velo station`

```bash
velo station search <texte>   # cherche une station par son nom (expressions régulières)
velo station list             # liste toutes les stations avec leur identifiant
```

### `velo favorites`

```bash
velo favorites            # état des stations favorites
velo favorites add <id>   # ajoute une station (10 maximum)
velo favorites remove <id>
```

Les favoris sont enregistrés dans un fichier géré par l'outil (et non dans `config.yaml`).

### `velo alerts [--low-bikes N] [--low-docks N]`

Affiche les alertes classées par type : hors service, vide ou presque vide, pleine ou presque pleine. Les seuils viennent de `config.yaml` et peuvent être remplacés le temps d'une commande.

### `velo dashboard [--refresh SECONDES]`

Tableau de bord mis à jour automatiquement (60 secondes minimum) : en-tête avec compte à rebours, statistiques globales, favoris et alertes. En cas d'erreur réseau, les dernières données restent affichées et le problème est signalé. `Ctrl+C` pour quitter.

### `velo collect [--interval SECONDES] [--duration DUREE | --until "AAAA-MM-JJ HH:MM" | --once]`

Enregistre à intervalle régulier l'état de toutes les stations.

| Option       | Rôle                                                             |
| ------------ | ---------------------------------------------------------------- |
| _(aucune)_   | La collecte tourne jusqu'à `Ctrl+C`                              |
| `--interval` | Secondes entre deux relevés (défaut : configuration, minimum 60) |
| `--duration` | Arrêt automatique après une durée (ex. `3h`)                     |
| `--until`    | Arrêt automatique à une date et une heure                        |
| `--once`     | Un seul relevé, puis arrêt                                       |

Un bilan (nombre de relevés, début, fin) est affiché à la fin, même après `Ctrl+C`. Une erreur réseau est journalisée et la collecte réessaie sans s'arrêter.

### `velo history [--from AAAA-MM-JJ] [--to AAAA-MM-JJ]`

Affiche les périodes de collecte, numérotées de la plus ancienne à la plus récente, avec début, fin, durée et nombre de relevés.

```
$ velo history
Historique V'Lille : 3 périodes, 292 relevés
#  Début             Fin               Durée   Relevés
1  18/11/2026 07:15  18/11/2026 10:15  3 h 00  88
2  19/11/2026 07:14  19/11/2026 10:13  2 h 59  86
3  20/11/2026 22:00  21/11/2026 02:00  4 h 00  118
```

### `velo query`

```bash
velo query --metric METRIQUE [METRIQUE ...] [sélection] [--by GROUPE] [--top N]
```

**Métriques**

| Métrique     | Définition                                      |
| ------------ | ----------------------------------------------- |
| `avg_bikes`  | Nombre moyen de vélos disponibles               |
| `avg_docks`  | Nombre moyen de places libres                   |
| `empty_rate` | Proportion des relevés où la station est vide   |
| `full_rate`  | Proportion des relevés où la station est pleine |

**Sélection des données**

| Option               | Rôle                                                  |
| -------------------- | ----------------------------------------------------- |
| `--date AAAA-MM-JJ`  | Un jour                                               |
| `--from`, `--to`     | Un intervalle de dates et d'heures                    |
| `--period N [N ...]` | Une ou plusieurs périodes (numéros de `velo history`) |
| `--days`             | `weekdays`, `weekend` ou une liste de jours           |
| `--hours`            | Une plage horaire, par exemple `7-9`                  |
| `--station <id>`     | Une seule station                                     |

**Regroupement et classement** : `--by` regroupe par `station`, `hour`, `weekday` ou `day` ; `--top N` limite l'affichage aux N premiers résultats.

Les résultats ne portent que sur les relevés disponibles : les interruptions ne sont jamais comblées ni estimées, et le nombre de relevés utilisés est toujours affiché.

```
$ velo query --metric empty_rate --days weekdays --hours 7-9 --by station --top 3
Données : périodes 1, 2 - 120 relevés
Avertissement : la sélection comporte des interruptions.
Station                empty_rate   Relevés
61 Gambetta            72 %         120
43 Gare Lille Flandres 65 %         120
12 Solférino           58 %         120
```

### Priorité des réglages

Pour tout réglage, l'ordre de priorité est toujours le même :

1. l'option donnée à la commande ;
2. sinon, la valeur de `config.yaml` ;
3. sinon, la valeur par défaut définie dans le code.

### Erreurs

Une erreur (réseau indisponible, identifiant inconnu, configuration invalide…) affiche un message clair, jamais une trace d'exception, et la commande se termine avec un code de sortie non nul.

## Configuration

Le fichier `config.yaml` est créé par `velo init`, modifiable à la main, et validé au démarrage de chaque commande. Une valeur invalide produit un message qui nomme le réglage concerné.

```yaml
network:
  name: V'Lille
  gbfs_url: https://media.ilevia.fr/opendata/gbfs.json
data:
  folder: /home/alice/.local/share/velo
refresh:
  max_age_days: 7 # au-delà : avertissement
collect:
  interval_seconds: 120 # minimum 60
alerts:
  low_bikes: 2 # 2 vélos ou moins : presque vide
  low_docks: 2 # 2 places ou moins : presque pleine
dashboard:
  refresh_seconds: 60 # minimum 60
logging:
  level: INFO
```

## Stockage des données

Un dossier par réseau, contenant les trois fichiers qui changent rarement et l'historique :

```
<dossier de données>/
└── vlille/
    ├── system_information.json
    ├── station_information.json
    ├── vehicle_types.json
    └── history/
        ├── 2026-11-18.csv
        └── 2026-11-19.csv
```

Chaque fichier CSV contient **une ligne par station et par relevé**. Les dates sont au format ISO 8601, en heure locale avec décalage horaire :

```csv
timestamp,station_id,bikes,docks,is_installed,is_renting,is_returning,last_reported
2026-11-18T08:14:00+01:00,42,3,17,true,true,true,2026-11-18T08:13:41+01:00
```

- Un fichier par jour, nommé d'après la date de chaque relevé. Une collecte qui passe minuit continue dans le fichier du jour suivant.
- Un relevé dont `last_updated` est identique au précédent n'est pas enregistré une seconde fois.

## Choix de conception

_(à compléter au fil de l'implémentation)_

Le cahier des charges demande de définir et justifier les points suivants :

- **Station hors service** : règle appliquée sur les champs `is_installed`, `is_renting`, `is_returning`. _(à compléter)_
- **Station vide ou presque vide** : seuil `alerts.low_bikes`. _(à compléter)_
- **Station pleine ou presque pleine** : seuil `alerts.low_docks`. _(à compléter)_
- **Recherche par nom** : choix pour la casse, les accents et la recherche partielle avec les expressions régulières. _(à compléter)_
- **Détection des périodes** : seuil d'écart entre deux relevés consécutifs au-delà duquel une nouvelle période commence (par exemple trois fois l'intervalle de collecte), et sa justification. _(à compléter)_

## Fonctionnalités avancées

_(à compléter : aucune fonctionnalité avancée n'est réalisée pour l'instant)_

Le cahier des charges propose notamment : plusieurs réseaux GBFS, graphiques (`--plot`), carte des stations, station la plus proche d'une adresse, stockage SQLite, tableau de bord interactif avec Textual, service web, etc. Chaque fonctionnalité réalisée devra être testée et documentée ici.

## Architecture du projet

_(structure cible, à ajuster)_

```
velo/
├── pyproject.toml          # commande `velo` déclarée dans [project.scripts]
├── uv.lock
├── README.md
├── src/velo/
│   ├── cli.py              # analyse des arguments (argparse)
│   ├── config.py           # lecture et validation de config.yaml
│   ├── gbfs.py             # seul module qui lit les fichiers GBFS
│   ├── models.py           # stations, état des stations
│   ├── storage.py          # lecture / écriture des CSV et des JSON
│   ├── analysis.py         # alertes, périodes, requêtes
│   └── display.py          # affichage (Rich / Textual)
└── tests/                  # tests pytest sur de petits jeux de données
```

Règles de conception retenues :

- **Aucune URL en dur** dans le code : seule l'URL de `gbfs.json` est lue dans la configuration, les autres fichiers en sont découverts.
- La lecture GBFS est **isolée dans un seul module** ; le reste de l'outil manipule ses propres objets.
- L'**affichage est séparé des calculs** : le tableau de bord réutilise les fonctions de `status`, `favorites` et `alerts`.

## Développement et tests

```bash
uv sync                # installe les dépendances
uv run pytest          # lance les tests (appels API simulés)
uv run ruff check      # vérifie le code
```

Exigences : tests `pytest`, `ruff check` sans erreur, docstrings et annotations de type, compatibilité **Windows et Linux** (`pathlib`, `encoding="utf-8"`, CSV ouverts avec `newline=""`), messages de suivi via le module `logging` (console et fichier de log).

## Ressources

- [Documentation GBFS v3.0](https://github.com/MobilityData/gbfs/blob/v3.0/gbfs.md)
- [Documentation GBFS v2.3](https://github.com/MobilityData/gbfs/blob/v2.3/gbfs.md)
- [GBFS de V'Lille](https://media.ilevia.fr/opendata/gbfs.json)
- [Jeux de données GBFS sous licence ouverte (transport.data.gouv.fr)](https://transport.data.gouv.fr/datasets?format=gbfs&licence=licence-ouverte)

## Équipe

_(à compléter : noms des quatre membres du groupe)_
