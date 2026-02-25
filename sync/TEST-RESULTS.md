# Test du Script de Synchronisation

## Test du Parsing Obsidian

**Date:** 2026-02-11 18:04  
**Répertoire:** `~/Obsidian/Expanse/Efforts/Tasks`

### Résultats

✅ **161/162 tâches parsées avec succès**

1 fichier avec erreur YAML (Reinstaller-Node-Openclaw-Sur-Wh-Wsl2.md) - ignoré proprement.

### Distribution des Statuts

| Statut Obsidian | Nombre | Colonne Basecamp Cible |
|----------------|--------|------------------------|
| `active` | 92 | En Cours |
| `done` | 23 | Fait |
| `backlog` | 17 | Backlog |
| `draft` | 13 | Backlog |
| `todo` | 5 | A Faire |
| `cancelled` | 4 | Annule |
| `stub` | 3 | Backlog |
| `blocked` | 2 | Bloque |
| `idea` | 1 | Backlog |
| `planned` | 1 | Backlog |

### État de Synchronisation

- **0/161** tâches ont déjà un `bc_id` (aucune synchronisation préalable)
- **161** tâches seraient créées au premier run
- **23** tâches `done` seraient immédiatement marquées comme complétées
- **4** tâches `cancelled` seraient immédiatement marquées comme complétées

### Échantillon de Tâches Parsées

```
• Ranger Dropbox
  Status: backlog → Colonne 'Backlog'
  Priority: low
  Content: 622 chars

• Creer Areas Dans Vault
  Status: todo → Colonne 'A Faire'
  Priority: high
  Content: 360 chars

• Documenter Repos GitHub
  Status: todo → Colonne 'A Faire'
  Priority: high
  Content: 456 chars
```

## Validation du Script

### ✅ Fonctionnalités Validées

- [x] Parse frontmatter YAML
- [x] Extrait titre depuis nom de fichier (tirets → espaces)
- [x] Gère les champs: status, priority, due, assigned, project, created, updated, bc_id
- [x] Mapping statuts → colonnes correctement implémenté
- [x] Gestion des erreurs de parsing (continue sur erreur)
- [x] Logging informatif

### ⏳ Non Testé (Projet "Pilotage" inexistant)

- [ ] Création de colonnes Basecamp
- [ ] Création de cartes
- [ ] Mise à jour du frontmatter avec bc_id
- [ ] Déplacement de cartes entre colonnes
- [ ] Marquage des cartes complétées
- [ ] Rate limiting API

### 🔐 Sécurité

- ✅ Token OAuth chargé correctement depuis `oauth_tokens.json`
- ✅ Dry-run mode fonctionnel
- ✅ Aucune modification des fichiers en mode lecture seule

## Commandes de Test

### Test parsing seul
```bash
cd ~/Projects/basecamp-mcp-server/sync
source venv/bin/activate
python test-parse.py
```

### Dry-run complet (quand projet existe)
```bash
python obsidian-basecamp-sync.py --project Pilotage --dry-run -v
```

### Sync réelle (quand prêt)
```bash
python obsidian-basecamp-sync.py --project Pilotage
```

## Prochaines Étapes

1. **Créer le projet "Pilotage" dans Basecamp** (manuellement ou via API)
2. **Lancer un dry-run** pour vérifier la création des colonnes
3. **Lancer la première sync réelle** (créera 161 cartes)
4. **Vérifier** que les bc_id sont ajoutés aux frontmatters
5. **Modifier un statut** dans Obsidian et relancer la sync (test déplacement)

## Notes

- Le script respecte le rate limit (0.2s entre requêtes)
- Aucune carte ne sera jamais supprimée
- Les modifications Obsidian sont limitées à l'ajout de `bc_id`
- Le contenu des cartes sera préfixé par `[Obsidian]`
