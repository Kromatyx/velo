# Vélo

Outil en ligne de commande pour consulter les stations du réseau de vélos en libre-service **V'Lille**, à partir des données ouvertes GBFS publiées par la Métropole Européenne de Lille et Ilévia.

Projet du module _Langage Interprété_ — ISEN Lille, 2026–2027.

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

| Partie | Contenu |
|---|---|
| En-tête | nom du réseau, date et heure des données, temps restant avant la prochaine actualisation |
| Réseau | les mêmes statistiques que `velo status` |
| Favoris | les stations de `velo favorites`, avec l'évolution du nombre de vélos et de places libres depuis la dernière actualisation (par exemple `9 (+0)`, `12 (-3)`) |
| Alertes | les mêmes alertes que `velo alerts`, pour toutes les stations du réseau |

Le tableau de bord réutilise les fonctions de `status`, `favorites` et `alerts` : les chiffres sont donc toujours identiques à ceux de ces commandes.

Option :

| Option | Effet | Valeur par défaut |
|---|---|---|
| `--refresh SECONDES` | durée entre deux actualisations (minimum 60) | `dashboard.refresh_seconds` de `config.yaml` (60) |

Les seuils des alertes sont ceux de `alerts.low_bikes` et `alerts.low_docks` dans `config.yaml`.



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

| Dossier / fichier | Rôle |
|---|---|
| `commands/` | Affichage et appel des fonctions : une commande par fichier |
| `gbfs.py` | Lecture des données de l'API, isolée dans un seul module |
| `models.py`, `history.py` | Objets et calculs réutilisés par plusieurs commandes |
| `tests/` | Tests automatiques, avec des données préparées à la main (l'API est simulée) |

Pour quitter le tableau de bord, appuyez sur **Ctrl+C**.

En cas d'erreur réseau pendant une actualisation, le tableau de bord conserve les dernières données affichées et signale le problème, au lieu de s'arrêter.

---
