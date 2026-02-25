# Quickstart Guide

## Installation (Une seule fois)

```bash
cd ~/Projects/basecamp-mcp-server/sync
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Utilisation Courante

### 1️⃣ Activer l'environnement

```bash
cd ~/Projects/basecamp-mcp-server/sync
source venv/bin/activate
```

### 2️⃣ Lister les projets Basecamp disponibles

```bash
python list-projects.py
```

### 3️⃣ Tester le parsing Obsidian (sans toucher Basecamp)

```bash
python test-parse.py
```

### 4️⃣ Dry-run (simulation de sync)

```bash
python obsidian-basecamp-sync.py --project Pilotage --dry-run
```

### 5️⃣ Sync réelle

```bash
python obsidian-basecamp-sync.py --project Pilotage
```

### 6️⃣ Sync avec verbose (debug)

```bash
python obsidian-basecamp-sync.py --project Pilotage -v
```

## Commandes Utiles

### Vérifier le token OAuth

```bash
cat ../oauth_tokens.json | jq '.basecamp'
```

### Compter les tâches sans bc_id

```bash
grep -L "bc_id:" ~/Obsidian/Expanse/Efforts/Tasks/*.md | wc -l
```

### Voir les tâches récemment synchronisées

```bash
grep -l "bc_id:" ~/Obsidian/Expanse/Efforts/Tasks/*.md | head -10
```

### Logs de la dernière sync

```bash
tail -50 sync.log
```

## Troubleshooting

### Erreur "Projet 'Pilotage' introuvable"

Le projet n'existe pas dans Basecamp. Créez-le :
1. Aller sur https://3.basecamp.com/6080255
2. New Project → "Pilotage"
3. Add a Card Table

### Erreur "Token expiré"

Regénérer le token OAuth :
```bash
cd ~/Projects/basecamp-mcp-server
# Suivre la procédure de renouvellement du token
```

### Erreur YAML dans un fichier Obsidian

Le fichier a un frontmatter YAML invalide. Le script l'ignore automatiquement et continue.

### Trop de requêtes API (rate limit)

Le script respecte déjà le rate limit (0.2s entre requêtes). Si l'erreur persiste, augmenter le délai :
```python
# Dans obsidian-basecamp-sync.py
RATE_LIMIT_SLEEP = 0.5  # Au lieu de 0.2
```

## Configuration Avancée

### Utiliser un fichier de config

Éditer `sync-config.json` :
```json
{
  "project": "Pilotage",
  "tasks_dir": "~/Obsidian/Expanse/Efforts/Tasks",
  "verbose": false
}
```

Puis :
```bash
python obsidian-basecamp-sync.py  # Utilise sync-config.json
```

### Sync automatique quotidienne

```bash
crontab -e
```

Ajouter :
```cron
0 9 * * * cd ~/Projects/basecamp-mcp-server/sync && source venv/bin/activate && python obsidian-basecamp-sync.py --project Pilotage >> sync.log 2>&1
```

## Workflow Recommandé

1. **Matin** : Vérifier les nouvelles tâches Obsidian
2. **Créer/modifier** des tâches dans Obsidian
3. **Lancer la sync** : `python obsidian-basecamp-sync.py --project Pilotage`
4. **Vérifier** dans Basecamp que les cartes sont à jour
5. **Partager** le board Basecamp avec ton équipe

Obsidian reste la SSOT (Single Source of Truth) — toutes les modifications se font là.
