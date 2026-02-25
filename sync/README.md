# Obsidian → Basecamp Sync

Synchronisation one-way des tâches Obsidian vers une Card Table Basecamp.

**Obsidian = SSOT (Single Source of Truth)**  
**Basecamp = Vue Kanban**

## Architecture

- **Source**: `~/Obsidian/Expanse/Efforts/Tasks/*.md` (fichiers Markdown avec frontmatter YAML)
- **Destination**: Card Table Basecamp (colonnes Kanban)
- **Mode**: One-way sync (Obsidian → Basecamp)
- **Idempotence**: Le script peut tourner plusieurs fois sans créer de doublons

## Installation

```bash
cd ~/Projects/basecamp-mcp-server/sync/
pip install -r requirements.txt
```

## Configuration

### 1. Token OAuth

Le script lit automatiquement le token depuis `../oauth_tokens.json`.

### 2. Fichier de config (optionnel)

Créer `sync-config.json` :

```json
{
  "project": "Pilotage",
  "tasks_dir": "~/Obsidian/Expanse/Efforts/Tasks",
  "token_file": "../oauth_tokens.json"
}
```

## Utilisation

### Dry-run (recommandé pour le premier lancement)

```bash
python obsidian-basecamp-sync.py --project Pilotage --dry-run
```

### Sync réelle

```bash
python obsidian-basecamp-sync.py --project Pilotage
```

### Avec verbose

```bash
python obsidian-basecamp-sync.py --project Pilotage --dry-run -v
```

### Options CLI

| Option | Description | Défaut |
|--------|-------------|--------|
| `--project` | ID ou nom du projet Basecamp | (obligatoire) |
| `--config` | Chemin vers sync-config.json | `./sync-config.json` |
| `--tasks-dir` | Répertoire des tâches Obsidian | `~/Obsidian/Expanse/Efforts/Tasks` |
| `--token-file` | Chemin vers oauth_tokens.json | `../oauth_tokens.json` |
| `--dry-run` | Mode simulation (aucune écriture) | `false` |
| `-v, --verbose` | Logging détaillé (DEBUG) | `false` |

## Mapping Statuts → Colonnes

| Statut Obsidian | Colonne Basecamp |
|----------------|------------------|
| `backlog`, `idea`, `planned`, `stub`, `draft` | **Backlog** |
| `todo` | **A Faire** |
| `active` | **En Cours** |
| `blocked` | **Bloque** |
| `done` | **Fait** |
| `cancelled` | **Annule** |

## Logique de Synchronisation

### Première sync (pas de `bc_id`)

1. Crée une carte dans Basecamp (colonne selon `status`)
2. Ajoute `bc_id` dans le frontmatter Obsidian
3. Contenu de la carte = body markdown du fichier
4. Préfixe `[Obsidian]` pour identifier les cartes synchronisées

### Syncs suivantes (`bc_id` existe)

1. Vérifie le statut Obsidian
2. Si `status = done` ou `cancelled` → marque la carte comme complétée
3. Sinon → déplace la carte vers la bonne colonne (si changement)

### Frontmatter Obsidian

```yaml
---
created: 2026-02-11
status: active
priority: high
due: 2026-02-15
project: "[[Pilotage]]"
bc_id: 1234567890  # Ajouté automatiquement lors de la première sync
---
```

## Sécurité

- ✅ **Aucune suppression** de cartes Basecamp
- ✅ **Aucune modification** du contenu des notes Obsidian (sauf ajout de `bc_id`)
- ✅ **Mode dry-run** pour tester sans risque
- ✅ **Respect du rate limit** Basecamp (50 req/10s)
- ✅ **Logging clair** de chaque action

## Contraintes & Limites

### Rate Limiting

Basecamp limite à **50 requêtes par 10 secondes**.  
Le script ajoute un délai de `0.2s` entre chaque requête API.

### Gestion d'erreurs

- Token expiré → exit(1) avec message clair
- Erreurs réseau → log + continue
- Projet introuvable → exit(1)

### Non-interactif

Le script peut tourner en cron (pas de prompts).

## Exemples

### Test avec verbose

```bash
python obsidian-basecamp-sync.py \
  --project "Pilotage" \
  --dry-run \
  --verbose
```

### Sync quotidienne automatique (cron)

```cron
0 9 * * * cd ~/Projects/basecamp-mcp-server/sync && python obsidian-basecamp-sync.py --project Pilotage >> sync.log 2>&1
```

## Debugging

### Vérifier les tâches parsées

```bash
python obsidian-basecamp-sync.py --project Pilotage --dry-run -v | grep "Tâches à synchroniser"
```

### Vérifier les colonnes existantes

```bash
python obsidian-basecamp-sync.py --project Pilotage --dry-run -v | grep "Colonnes existantes"
```

### Lister les projets Basecamp

```python
from obsidian_basecamp_sync import BasecampAPI, load_oauth_token
from pathlib import Path

token = load_oauth_token(Path("../oauth_tokens.json"))
api = BasecampAPI(token)
projects = api.get_projects()
for p in projects:
    print(f"{p['id']}: {p['name']}")
```

## Architecture du Code

```
obsidian-basecamp-sync.py
├── BasecampAPI          # Client API REST Basecamp
├── ObsidianParser       # Parser frontmatter YAML
├── SyncEngine           # Moteur de synchronisation
└── main()               # CLI & orchestration
```

## Prérequis

### 1. Créer un Projet Basecamp

Le script nécessite un projet Basecamp existant avec une Card Table.

**Option A: Via l'interface web Basecamp**
1. Aller sur https://3.basecamp.com/6080255
2. Créer un nouveau projet "Pilotage"
3. Ajouter un "Card Table" au projet

**Option B: Via l'API (automatique)**
```bash
# À implémenter si besoin
```

### 2. Vérifier le Token OAuth

```bash
cat ~/Projects/basecamp-mcp-server/oauth_tokens.json | jq '.basecamp.accessToken'
```

Le token doit être valide (expire le 2026-02-25).

## Tests Effectués

Voir `TEST-RESULTS.md` pour les résultats du test de parsing.

**Résumé:** 161/162 tâches Obsidian parsées avec succès, prêtes à être synchronisées.

## Roadmap

- [ ] Support des assignations (Basecamp assignees)
- [ ] Sync des commentaires Obsidian → Basecamp
- [ ] Webhooks Basecamp → Obsidian (bidirectionnel)
- [ ] Support de plusieurs projects simultanés
- [ ] Archivage des cartes complétées après X jours
- [ ] API helper pour créer un projet Basecamp depuis le script

## Licence

MIT
