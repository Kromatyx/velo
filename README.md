# Vélo

Outil en ligne de commande pour consulter les stations du réseau de vélos en libre-service **V'Lille**, à partir des données ouvertes GBFS publiées par la Métropole Européenne de Lille et Ilévia.

Projet du module _Langage Interprété_ - ISEN Lille, 2026–2027.

**Groupe :** RINTHARAMY Noa, LECORNET Noah, RAKOTOMAVO Louis-Mathis, MICHEL Quentin

---

## Installation

### 1. Installer uv (si non installé préalablement)

Linux / macOS :

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Windows (PowerShell) :

```powershell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Fermez puis rouvrez le terminal, et vérifiez que uv est bien installé :

```bash
uv --version
```

### 2. Récupérer le projet depuis GitHub

```bash
git clone https://github.com/Kromatyx/velo
cd velo
```

### 3. Installer l'outil

Depuis le dossier `velo` :

```bash
uv tool install .
```

### 4. Vérifier que ça marche

```bash
velo --help
```

La liste des commandes disponibles s'affiche.

> **En cas d'erreur** (`command not found: velo`, ou « velo n'est pas reconnu… » sous Windows) : le dossier où uv installe les outils n'est pas encore dans le `PATH`. Lancez :
>
> ```bash
> uv tool update-shell
> ```
>
> puis fermez et rouvrez le terminal, et relancez `velo --help`.

### 5. Premier lancement

```bash
velo init
```

Crée la configuration et le dossier de données, et vérifie la connexion avec V'Lille (voir [`velo init`](#velo-init)).

### Mettre à jour ou désinstaller

Après un `git pull`, réinstallez l'outil pour prendre en compte les modifications :

```bash
uv tool install --reinstall .
```

Pour le désinstaller :

```bash
uv tool uninstall velo
```

---

## Commandes disponibles

Toutes les commandes se lancent avec `velo ...`.

### `velo init`

Prépare l'outil. À lancer une seule fois après l'installation.

```bash
velo init
```

Crée le fichier de configuration `config.yaml` avec les valeurs par défaut (réseau V'Lille).

| Option    | Effet                                                                |
| --------- | -------------------------------------------------------------------- |
| (aucune)  | Crée la configuration. Si elle existe déjà, elle n'est pas modifiée. |
| `--force` | Remplace la configuration existante par celle par défaut.            |

Emplacement du fichier : `~/.config/velo/config.yaml` (sous Windows : `C:\Users\<nom>\.config\velo\config.yaml`).

La commande crée ensuite le dossier de données (par défaut `~/.local/share/velo/`, réglage `data.folder`) et télécharge une première fois les données du réseau, comme `velo refresh`. Si V'Lille ne répond pas, un avertissement s'affiche mais la configuration reste créée : il suffira de lancer `velo refresh` plus tard.

`--force` sert aussi à repartir de zéro quand `config.yaml` est invalide : c'est la seule commande qui fonctionne dans ce cas.

---

### `velo refresh`

Met à jour les données du réseau qui changent rarement.

```bash
velo refresh
```

Retélécharge depuis V'Lille les trois fichiers suivants et les enregistre dans le dossier de données du réseau :

| Fichier                    | Contenu                                                   |
| -------------------------- | --------------------------------------------------------- |
| `station_information.json` | liste des stations (identifiant, nom, position, capacité) |
| `system_information.json`  | informations sur le réseau                                |
| `vehicle_types.json`       | types de vélos                                            |

Les adresses de ces fichiers ne sont pas écrites dans le code : elles sont lues dans le fichier `gbfs.json` du réseau, dont l'adresse est dans `config.yaml` (`network.gbfs_url`).

À la fin, la commande affiche la date de la mise à jour et le nombre de stations.

```
$ velo refresh
V'Lille mis à jour le 10/12/2026 à 08:20 (268 stations)
```

---

### `velo status`

Affiche un résumé de l'état actuel du réseau.

```bash
velo status
```

```
V'Lille - données du 23/11/2026 à 10:25
Stations   en service 263 / 268   hors service 5
           vides 15   pleines 5
Vélos      disponibles 1987   places libres 3094
           taux de remplissage 39 %
```

L'état des stations est retéléchargé à chaque lancement : la date affichée est celle des données (`last_updated`), pas celle de votre ordinateur.

| Information         | Définition                                                                                                 |
| ------------------- | ---------------------------------------------------------------------------------------------------------- |
| En service          | station installée, qui loue et qui reçoit des vélos (`is_installed`, `is_renting` et `is_returning` vrais) |
| Hors service        | au moins l'un de ces trois champs est faux                                                                 |
| Vide                | station en service sans aucun vélo disponible                                                              |
| Pleine              | station en service sans aucune place libre                                                                 |
| Taux de remplissage | vélos disponibles / (vélos disponibles + places libres)                                                    |

Une station hors service n'est pas comptée comme vide ou pleine.

Cas particuliers :

| Situation                                                                           | Comportement                                                                     |
| ----------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| Fichiers de `velo refresh` absents ou plus anciens que `refresh.max_age_days` jours | Un avertissement invite à lancer `velo refresh`, le résumé s'affiche quand même. |
| Problème réseau ou données invalides                                                | Message d'erreur clair, sans trace Python, et code de sortie non nul.            |

---

### `velo station`

Consulte les stations du réseau. Deux sous-commandes.

#### `velo station list` — lister toutes les stations

```bash
velo station list
```

Affiche toutes les stations du réseau avec leur identifiant, triées par nom.

```
ID     Station
44     Gare Lille Europe
43     Gare Lille Flandres
...
```

L'identifiant (colonne `ID`) identifie la station de façon unique.

#### `velo station search <texte>` — chercher une station par son nom

```bash
velo station search gare
```

Affiche uniquement les stations dont le nom correspond au texte donné.

```
ID     Station
44     Gare Lille Europe
43     Gare Lille Flandres
```

La recherche utilise une **expression régulière** :

- la **casse est ignorée** : `gare`, `GARE` et `Gare` donnent le même résultat ;
- la recherche est **partielle** : le texte peut se trouver n'importe où dans le nom ;
- les **accents comptent** : `eglise` ne trouve pas `Église` ;
- les résultats sont triés par nom.

Quelques exemples (mettre le motif entre guillemets si besoin) :

| Commande                             | Résultat                                        |
| ------------------------------------ | ----------------------------------------------- |
| `velo station search gare`           | stations dont le nom contient « gare »          |
| `velo station search "^gare"`        | stations dont le nom **commence** par « gare »  |
| `velo station search "flandres$"`    | stations dont le nom **finit** par « flandres » |
| `velo station search "gare\|vauban"` | stations contenant « gare » **ou** « vauban »   |

Cas particuliers :

| Situation                             | Comportement                                 |
| ------------------------------------- | -------------------------------------------- |
| Aucune station ne correspond          | Un message l'indique.                        |
| Expression invalide (par exemple `(`) | Message d'erreur clair, sans trace Python.   |
| Données des stations absentes         | Message d'erreur invitant à les télécharger. |

---

### `velo favorites`

Gère une liste de stations choisies par l'utilisateur (10 au maximum) et affiche leur état. Aucune station n'est ajoutée automatiquement : un favori n'apparaît dans la liste que si vous l'avez ajouté vous-même avec `velo favorites add`.

#### `velo favorites` : afficher l'état des favoris

```bash
velo favorites
```

```
ID  Station        Vélos  Places
33  Port de Lille  10     14
```

L'état des stations est téléchargé à chaque lancement. Sans favori, la commande explique comment en ajouter.

#### `velo favorites add <id>` : ajouter une station

```bash
velo favorites add 33
```

L'identifiant se trouve avec `velo station search` ou `velo station list`.

#### `velo favorites remove <id>` : retirer une station

```bash
velo favorites remove 33
```

Erreurs possibles (message clair, code de sortie non nul) :

| Commande | Cas d'erreur                                                              |
| -------- | ------------------------------------------------------------------------- |
| `add`    | identifiant inconnu, station déjà en favori, ou liste pleine (10 favoris) |
| `remove` | station absente des favoris                                               |

Les favoris sont enregistrés dans un fichier géré par l'outil (dans le dossier de données), et non dans `config.yaml`.

---

### `velo alerts`

Affiche les stations à problème, classées par type.

```bash
velo alerts
velo alerts --low-bikes 5
velo alerts --low-docks 3
```

```
V'Lille - alertes du 10/12/2026 à 08:34

Hors service (4)        178 La Fileuse, 224 Centre Nautique, 266 Mairie de Quartier Ouest, 269 Delory Barbieux

Vide ou presque (57)    5 Massena (0), 6 Republique Beaux Arts (0), 7 Place de Strasbourg (2), ...

Pleine ou presque (15)  2 Universite Catholique (1 place), 18 Voltaire (2 places), 19 Rue Royale (0 places), ...
```

Types d'alertes :

| Alerte                   | Définition                                                                        |
| ------------------------ | --------------------------------------------------------------------------------- |
| Hors service             | station dont `is_installed`, `is_renting` ou `is_returning` est faux              |
| Vide ou presque vide     | station en service dont le nombre de vélos est inférieur ou égal au seuil         |
| Pleine ou presque pleine | station en service dont le nombre de places libres est inférieur ou égal au seuil |

Le nombre entre parenthèses est le nombre de vélos (ou de places libres) de la station. Une station hors service n'est signalée qu'une fois : elle n'apparaît pas une seconde fois comme vide ou pleine.

Options :

| Option          | Effet                                         | Valeur par défaut                       |
| --------------- | --------------------------------------------- | --------------------------------------- |
| `--low-bikes N` | seuil « presque vide » pour cette exécution   | `alerts.low_bikes` de `config.yaml` (2) |
| `--low-docks N` | seuil « presque pleine » pour cette exécution | `alerts.low_docks` de `config.yaml` (2) |

L'ordre de priorité est toujours : l'option donnée à la commande, sinon la valeur de `config.yaml`, sinon la valeur par défaut du code.

S'il n'y a aucune alerte, la commande l'indique. En cas de problème réseau, un message d'erreur clair s'affiche et la commande se termine avec un code de sortie non nul.

---

### `velo dashboard`

Affiche un tableau de bord du réseau, mis à jour automatiquement.

```bash
velo dashboard
velo dashboard --refresh 120
```

```
╔══════════════════════ Tableau de bord vélo ══════════════════════╗
║ V'Lille • données du 10/12/2026 à 09:02 • prochaine actualisation dans 01:00 ║
╚═════════════════════════ Ctrl+C pour quitter ═══════════════════╝
╭──────────────────────────── Réseau ────────────────────────────╮
│   Indicateur                                           Valeur   │
│   Stations en service                               264 / 268   │
│   Stations hors service                                     4   │
│   Stations vides                                           25   │
│   Stations pleines                                          6   │
│   Vélos disponibles                                      2002   │
│   Places libres                                          3089   │
│   Taux de remplissage                                    38 %   │
╰─────────────────────────────────────────────────────────────────╯
╭──────────────────────────── Favoris ────────────────────────────╮
│   ID   Station          Vélos disponibles   Places libres       │
│   33   Port de Lille               9 (+0)         15 (+0)       │
│ Évolution depuis la dernière actualisation entre parenthèses.   │
╰─────────────────────────────────────────────────────────────────╯
╭──────────────────────────── Alertes ────────────────────────────╮
│   Type              Station                  Disponibilité      │
│   Hors service      Centre Nautique                      —      │
│   Vide ou presque   Massena                      1 vélo(s)      │
│   Pleine ou presque Universite Catholique  0 place(s) libre(s)  │
│   ...                                                           │
╰─────────────────────────────────────────────────────────────────╯
Prochaine actualisation dans 00:54
```

L'écran comporte quatre parties :

| Partie  | Contenu                                                                                                                                                      |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| En-tête | nom du réseau, date et heure des données, temps restant avant la prochaine actualisation                                                                     |
| Réseau  | les mêmes statistiques que `velo status`                                                                                                                     |
| Favoris | les stations de `velo favorites`, avec l'évolution du nombre de vélos et de places libres depuis la dernière actualisation (par exemple `9 (+0)`, `12 (-3)`) |
| Alertes | les mêmes alertes que `velo alerts`, pour toutes les stations du réseau                                                                                      |

Le tableau de bord réutilise les fonctions de `status`, `favorites` et `alerts` : les chiffres sont donc toujours identiques à ceux de ces commandes.

Option :

| Option               | Effet                                        | Valeur par défaut                                 |
| -------------------- | -------------------------------------------- | ------------------------------------------------- |
| `--refresh SECONDES` | durée entre deux actualisations (minimum 60) | `dashboard.refresh_seconds` de `config.yaml` (60) |

Les seuils des alertes sont ceux de `alerts.low_bikes` et `alerts.low_docks` dans `config.yaml`.

Pour quitter le tableau de bord, appuyez sur **Ctrl+C**.

En cas d'erreur réseau pendant une actualisation, le tableau de bord conserve les dernières données affichées et signale le problème, au lieu de s'arrêter.

---

### `velo collect`

Enregistre l'état de toutes les stations du réseau à intervalle régulier. L'outil n'est pas fait pour tourner en permanence : lancez la collecte sur les créneaux que vous voulez étudier.

```bash
velo collect
velo collect --duration 3h
velo collect --until "2026-12-11 10:00"
velo collect --once
velo collect --interval 300 --duration 1h30m
```

```
$ velo collect --duration 2m --interval 60
Relevé du 2026-12-10T09:29:04+01:00 enregistré (267 stations)
Relevé du 2026-12-10T09:30:04+01:00 enregistré (267 stations)
Collecte terminée : 2 relevé(s), du 10/12/2026 09:29:04 au 10/12/2026 09:30:04.
```

Un **relevé** est l'état de toutes les stations à un instant donné. Chaque relevé s'affiche au moment où il est enregistré, et un bilan s'affiche à la fin : nombre de relevés, date du premier et du dernier. Les dates sont celles des données V'Lille (`last_updated`), pas celles de votre ordinateur.

Options :

| Option                       | Effet                                                     | Valeur par défaut                                 |
| ---------------------------- | --------------------------------------------------------- | ------------------------------------------------- |
| (aucune)                     | La collecte tourne jusqu'à Ctrl+C.                        |                                                   |
| `--interval SECONDES`        | secondes entre deux relevés (minimum 60)                  | `collect.interval_seconds` de `config.yaml` (120) |
| `--duration DUREE`           | arrêt automatique après une durée                         |                                                   |
| `--until "AAAA-MM-JJ HH:MM"` | arrêt automatique à une date et une heure (dans le futur) |                                                   |
| `--once`                     | un seul relevé, puis arrêt                                |                                                   |

`--duration`, `--until` et `--once` ne peuvent pas être combinés. La durée s'écrit avec les unités `h`, `m` et `s` (`30s`, `15m`, `3h`, `1h30m`) ; un nombre seul est compté en **secondes** (`--duration 60` = une minute).

Stockage :

- Un fichier CSV par jour, nommé d'après la date du relevé (`AAAA-MM-JJ.csv`), dans le dossier `history` du réseau (par défaut `~/.local/share/velo/V'Lille/history/`).
- Plusieurs collectes le même jour écrivent dans le même fichier ; une collecte qui passe minuit continue dans le fichier du jour suivant.
- Chaque ligne correspond à une station dans un relevé : `timestamp`, `station_id`, `bikes`, `docks`, `is_installed`, `is_renting`, `is_returning`, `last_reported`.

Cas particuliers :

| Situation                                                                                       | Comportement                                                                                     |
| ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| V'Lille n'a pas publié de nouvelles données depuis le dernier relevé (`last_updated` identique) | Le relevé n'est pas enregistré une seconde fois (« Relevé ignoré : last_updated est inchangé »). |
| Erreur réseau ou données invalides                                                              | L'erreur est journalisée et la collecte réessaie au relevé suivant, sans s'arrêter.              |
| Ctrl+C pendant la collecte                                                                      | La collecte s'arrête proprement et affiche quand même le bilan.                                  |
| Aucun nouveau relevé pendant la collecte                                                        | Le bilan l'indique.                                                                              |
| `--duration` plus courte que l'intervalle                                                       | Un seul relevé est pris (le suivant tomberait après la fin).                                     |

---

### `velo history`

Affiche ce qui a été collecté : les périodes de collecte, numérotées de la plus ancienne à la plus récente.

```bash
velo history
velo history --from 2026-12-01 --to 2026-12-10
```

```
$ velo history
Historique V'Lille : 3 période(s), 186 relevé(s)

#   Début                 Fin                   Durée         Relevés
1   08/12/2026 07:15  08/12/2026 10:15  3 h 00        91
2   09/12/2026 07:14  09/12/2026 08:44  1 h 30        46
3   10/12/2026 09:21  10/12/2026 10:57  1 h 36        49
```

Pour chaque période : son début, sa fin, sa durée et son nombre de relevés. Le numéro de la période (colonne `#`) est celui à donner à `velo query --period`.

**Qu'est-ce qu'une période ?** Une suite de relevés sans interruption. Deux relevés consécutifs appartiennent à la même période si leur écart est **inférieur à trois fois l'intervalle de collecte** (`collect.interval_seconds`, soit 3 × 120 s = 6 minutes par défaut). Au-delà, une nouvelle période commence.

Pourquoi trois fois l'intervalle :

- un ou deux relevés peuvent manquer sans qu'il y ait vraiment d'interruption : erreur réseau ponctuelle, ou V'Lille qui n'a pas mis à jour ses données entre deux relevés (le relevé est alors ignoré) ;
- avec un seuil de 2 × l'intervalle, un seul relevé manqué couperait la période en deux ;
- avec un seuil plus grand, deux collectes lancées à quelques minutes d'écart seraient fusionnées alors qu'il manque des données entre les deux.

Une période ne dépend donc ni des fichiers ni des commandes lancées : un fichier peut contenir plusieurs périodes, une période peut s'étendre sur deux fichiers (collecte qui passe minuit), et deux collectes lancées à moins de 6 minutes d'écart forment une seule période.

Options :

| Option              | Effet                                             |
| ------------------- | ------------------------------------------------- |
| `--from AAAA-MM-JJ` | ne garde que les relevés à partir de ce jour      |
| `--to AAAA-MM-JJ`   | ne garde que les relevés jusqu'à ce jour (inclus) |

Cas particuliers :

| Situation                               | Comportement                                            |
| --------------------------------------- | ------------------------------------------------------- |
| Aucun relevé (ou aucun entre les dates) | Un message l'indique et invite à lancer `velo collect`. |
| Date invalide, ou `--from` après `--to` | Message d'erreur clair, sans trace Python.              |
| Ligne mal formée dans un fichier CSV    | La ligne est ignorée, avec un avertissement.            |

---

### `velo query`

Analyse l'historique enregistré par `velo collect` : calcule une ou plusieurs métriques sur une sélection de relevés.

```bash
velo query --metric empty_rate
velo query --metric avg_bikes avg_docks --station 33
velo query --metric empty_rate --days weekdays --hours 7-9 --by station --top 3
velo query --metric full_rate --period 1 2 --by hour
```

```
$ velo query --metric empty_rate avg_bikes --by station --top 3
Données : périodes 1 - 12 relevé(s)

Groupe                            empty_rate       avg_bikes     Relevés
Alsace                                 100 %            0.00          12
Artois                                 100 %            0.00          12
Centre Nautique                        100 %            0.00          12
```

La première ligne indique les périodes utilisées et le nombre de relevés pris en compte. La colonne `Relevés` donne ce nombre pour chaque ligne du résultat.

Métriques (`--metric`, obligatoire, une ou plusieurs) :

| Métrique     | Définition                                                  |
| ------------ | ----------------------------------------------------------- |
| `avg_bikes`  | nombre moyen de vélos disponibles                           |
| `avg_docks`  | nombre moyen de places libres                               |
| `empty_rate` | proportion des relevés où la station n'a aucun vélo         |
| `full_rate`  | proportion des relevés où la station n'a aucune place libre |

Sans `--station` ni `--by`, les métriques portent sur l'ensemble des stations (ligne `Réseau`).

Sélection des relevés (options combinables) :

| Option               | Effet                                                                                                         |
| -------------------- | ------------------------------------------------------------------------------------------------------------- |
| (aucune)             | tout l'historique                                                                                             |
| `--date AAAA-MM-JJ`  | un seul jour                                                                                                  |
| `--from`, `--to`     | un intervalle : `AAAA-MM-JJ` ou `"AAAA-MM-JJ HH:MM"` ; une date seule pour `--to` inclut toute la journée     |
| `--period N [N ...]` | une ou plusieurs périodes, par leur numéro dans `velo history`                                                |
| `--days JOURS`       | `weekdays` (lundi-vendredi), `weekend`, ou une liste séparée par des virgules (`lundi,mercredi` ou `mon,wed`) |
| `--hours DEBUT-FIN`  | une plage horaire, par exemple `7-9` (de 7 h 00 à 8 h 59)                                                     |
| `--station ID`       | une seule station (identifiant de `velo station search`)                                                      |

`--date` ne peut pas être combiné avec `--from` ou `--to`.

Regroupement et classement :

| Option        | Effet                                                                                   |
| ------------- | --------------------------------------------------------------------------------------- |
| `--by GROUPE` | une ligne par `station`, `hour` (heure), `weekday` (jour de la semaine) ou `day` (date) |
| `--top N`     | n'affiche que les N premières lignes                                                    |

Les résultats sont triés par la première métrique demandée, de la plus grande à la plus petite valeur.

Données manquantes :

- Les résultats ne portent que sur les relevés réellement enregistrés : les interruptions ne sont jamais comblées ni estimées.
- Si la sélection s'étend sur plusieurs périodes, un avertissement le signale (« la sélection comporte des interruptions »).

Cas particuliers :

| Situation                                                     | Comportement                                                                    |
| ------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Aucune donnée sur la sélection                                | Message d'erreur listant les périodes disponibles, code de sortie non nul.      |
| Numéro de période inconnu                                     | Message d'erreur listant les périodes disponibles.                              |
| Option invalide (date, jours, plage horaire, `--top`)         | Message d'erreur clair, sans trace Python.                                      |
| Noms des stations indisponibles (`velo refresh` jamais lancé) | Un avertissement s'affiche et les stations sont désignées par leur identifiant. |

---

## Organisation du projet

```
velo/
├── pyproject.toml          # configuration du projet et déclaration de la commande velo
├── .python-version         # version de Python utilisée
├── .gitignore
├── src/
│   └── velo/
│       ├── __init__.py
│       ├── cli.py          # lecture des commandes tapées (argparse) et appel de la bonne commande
│       ├── config.py       # lecture, création et validation de config.yaml
│       ├── gbfs.py         # seul module qui télécharge et lit les données GBFS
│       ├── models.py       # objets partagés par toutes les commandes (stations, relevés...)
│       ├── history.py      # calcul des périodes de collecte
│       ├── log.py          # configuration des messages de suivi (logging)
│       └── commands/       # un fichier par commande
│           ├── init.py
│           ├── refresh.py
│           ├── status.py
│           ├── station.py
│           ├── favorites.py
│           ├── alerts.py
│           ├── dashboard.py
│           ├── collect.py
│           ├── history.py
│           └── query.py
└── tests/                  # tests pytest
```

| Dossier / fichier         | Rôle                                                                         |
| ------------------------- | ---------------------------------------------------------------------------- |
| `commands/`               | Affichage et appel des fonctions : une commande par fichier                  |
| `gbfs.py`                 | Lecture des données de l'API, isolée dans un seul module                     |
| `models.py`, `history.py` | Objets et calculs réutilisés par plusieurs commandes                         |
| `tests/`                  | Tests automatiques, avec des données préparées à la main (l'API est simulée) |
