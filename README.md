# Vélo

Outil en ligne de commande pour consulter les stations du réseau de vélos en libre-service **V'Lille**, à partir des données ouvertes GBFS publiées par la Métropole Européenne de Lille et Ilévia.

Projet du module *Langage Interprété* — ISEN Lille, 2026–2027.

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

### 2. Importer le projet depuis GitHub

```bash
git clone <https://github.com/Kromatyx/velo>
cd velo
```

### 3. Installer les dépendances

```bash
uv sync
```

### Activer l'environnement virtuel

`uv sync` crée le dossier `.venv` mais ne l'active pas. Une fois activé, `(velo)` s'affiche devant l'invite de commande et la commande `velo` fonctionne directement, sans `uv run` ni `uv tool install`.

Windows (PowerShell) :

```powershell
.venv\Scripts\Activate.ps1
```

Si PowerShell indique que l'exécution de scripts est désactivée, autorisez-la une fois pour votre utilisateur, puis recommencez :

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Linux / macOS :

```bash
source .venv/bin/activate
```

Dans VS Code, vous pouvez éviter cette étape : `Ctrl+Maj+P`, **Python: Select Interpreter**, puis choisissez l'interpréteur du dossier `.venv`. Les nouveaux terminaux l'activent automatiquement.

Pour désactiver l'environnement :

```bash
deactivate
```

Les modifications du code sont prises en compte immédiatement, sans réinstaller.

### 4. Vérifier que ça marche

```bash
velo --help
```

La liste des commandes disponibles s'affiche.

---

## Commandes disponibles

Toutes les commandes se lancent avec `velo ...`.

### `velo init`

Prépare l'outil. À lancer une seule fois après l'installation.

```bash
velo init
```

Crée le fichier de configuration `config.yaml` avec les valeurs par défaut (réseau V'Lille).

| Option | Effet |
|---|---|
| (aucune) | Crée la configuration. Si elle existe déjà, elle n'est pas modifiée. |
| `--force` | Remplace la configuration existante par celle par défaut. |

Emplacement du fichier : `~/.config/velo/config.yaml` (sous Windows : `C:\Users\<nom>\.config\velo\config.yaml`).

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

| Commande | Résultat |
|---|---|
| `velo station search gare` | stations dont le nom contient « gare » |
| `velo station search "^gare"` | stations dont le nom **commence** par « gare » |
| `velo station search "flandres$"` | stations dont le nom **finit** par « flandres » |
| `velo station search "gare\|vauban"` | stations contenant « gare » **ou** « vauban » |

Cas particuliers :

| Situation | Comportement |
|---|---|
| Aucune station ne correspond | Un message l'indique. |
| Expression invalide (par exemple `(`) | Message d'erreur clair, sans trace Python. |
| Données des stations absentes | Message d'erreur invitant à les télécharger. |

---

## Développement

```bash
uv run pytest        # lancer les tests
uv run ruff check    # vérifier le style du code
```

Organisation du code :

```
src/velo/
├── cli.py        # lecture des commandes tapées (argparse)
├── config.py     # lecture et création de config.yaml
└── commands/     # un fichier par commande
    ├── init.py
    └── station.py
tests/
```

