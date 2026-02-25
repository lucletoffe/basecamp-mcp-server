#!/usr/bin/env python3
"""
Obsidian → Basecamp One-Way Sync
Synchronise les tâches Obsidian vers une Card Table Basecamp.
Obsidian = SSOT (Single Source of Truth)
"""

import argparse
import json
import logging
import os
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import frontmatter
import requests
import yaml


# ============================================================================
# Configuration
# ============================================================================

ACCOUNT_ID = "6080255"
API_BASE = f"https://3.basecampapi.com/{ACCOUNT_ID}"
USER_AGENT = "OpenClaw Sync (luc@undust.co)"
RATE_LIMIT_SLEEP = 0.2  # 50 req/10s = 0.2s entre chaque requête

# Mapping statuts Obsidian -> Colonnes Basecamp
STATUS_MAPPING = {
    "backlog": "Backlog",
    "idea": "Backlog",
    "planned": "Backlog",
    "stub": "Backlog",
    "draft": "Backlog",
    "todo": "A Faire",
    "active": "En Cours",
    "blocked": "Bloque",
    "done": "Fait",
    "cancelled": "Annule",
}

# Colonnes à créer (ordre d'affichage)
COLUMN_ORDER = ["Backlog", "A Faire", "En Cours", "Bloque", "Fait", "Annule"]


# ============================================================================
# Data Classes
# ============================================================================

@dataclass
class Task:
    """Représente une tâche Obsidian."""
    filepath: Path
    title: str
    status: Optional[str]
    priority: Optional[str]
    due: Optional[str]
    assigned: Optional[str]
    project: Optional[str]
    created: Optional[str]
    updated: Optional[str]
    bc_id: Optional[str]  # Basecamp card ID
    content: str  # Body markdown après frontmatter
    frontmatter: Dict[str, Any]  # Frontmatter original


# ============================================================================
# Basecamp API Client
# ============================================================================

class BasecampAPI:
    """Client pour l'API REST Basecamp 3."""
    
    def __init__(self, access_token: str, dry_run: bool = False):
        self.access_token = access_token
        self.dry_run = dry_run
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {access_token}",
            "User-Agent": USER_AGENT,
            "Content-Type": "application/json",
        })
        
    def _request(self, method: str, endpoint: str, **kwargs) -> Optional[Dict]:
        """Effectue une requête API avec gestion d'erreurs."""
        url = f"{API_BASE}{endpoint}"
        
        if self.dry_run and method.upper() not in ["GET", "HEAD"]:
            logging.info(f"[DRY-RUN] {method.upper()} {endpoint}")
            logging.debug(f"[DRY-RUN] Payload: {kwargs.get('json', {})}")
            return {"dry_run": True}
        
        try:
            time.sleep(RATE_LIMIT_SLEEP)  # Rate limiting
            response = self.session.request(method, url, **kwargs)
            response.raise_for_status()
            
            # Certaines requêtes (PUT, DELETE) peuvent ne pas retourner de JSON
            if response.status_code == 204 or not response.content:
                return {}
            
            return response.json()
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 401:
                logging.error("Token OAuth expiré ou invalide")
                sys.exit(1)
            logging.error(f"HTTP Error {e.response.status_code}: {e.response.text}")
            raise
        except Exception as e:
            logging.error(f"Request failed: {e}")
            raise
    
    def get_projects(self) -> List[Dict]:
        """Liste tous les projets Basecamp."""
        return self._request("GET", "/projects.json") or []
    
    def get_project_by_name(self, name: str) -> Optional[Dict]:
        """Trouve un projet par nom."""
        projects = self.get_projects()
        for project in projects:
            if project.get("name", "").lower() == name.lower():
                return project
        return None
    
    def get_card_table(self, project_id: int) -> Optional[Dict]:
        """Récupère la Card Table d'un projet."""
        project = self._request("GET", f"/projects/{project_id}.json")
        if not project:
            return None
        
        # Cherche le dock de type "Kanban::Tray"
        for dock in project.get("dock", []):
            if dock.get("name") == "card_table":
                card_table_url = dock.get("url")
                if card_table_url:
                    # Extrait l'endpoint depuis l'URL complète
                    endpoint = card_table_url.replace(f"https://3.basecampapi.com/{ACCOUNT_ID}", "")
                    return self._request("GET", endpoint)
        
        logging.error(f"Aucune Card Table trouvée pour le projet {project_id}")
        return None
    
    def get_columns(self, card_table_id: int) -> List[Dict]:
        """Liste les colonnes d'une Card Table."""
        return self._request("GET", f"/buckets/{card_table_id}/card_tables/lists.json") or []
    
    def create_column(self, card_table_id: int, title: str) -> Dict:
        """Crée une nouvelle colonne."""
        logging.info(f"Création de la colonne '{title}'")
        return self._request(
            "POST",
            f"/buckets/{card_table_id}/card_tables/lists.json",
            json={"title": title}
        )
    
    def get_cards(self, column_id: int) -> List[Dict]:
        """Liste les cartes d'une colonne."""
        return self._request("GET", f"/buckets/{column_id}/cards.json") or []
    
    def create_card(self, column_id: int, title: str, content: str, due_on: Optional[str] = None) -> Dict:
        """Crée une nouvelle carte dans une colonne."""
        logging.info(f"Création de la carte '{title}'")
        payload = {
            "title": title,
            "content": f"[Obsidian]\n\n{content}",
        }
        if due_on:
            payload["due_on"] = due_on
        
        return self._request(
            "POST",
            f"/buckets/{column_id}/cards.json",
            json=payload
        )
    
    def update_card(self, card_id: int, bucket_id: int, **kwargs) -> Dict:
        """Met à jour une carte existante."""
        logging.info(f"Mise à jour de la carte {card_id}")
        return self._request(
            "PUT",
            f"/buckets/{bucket_id}/cards/{card_id}.json",
            json=kwargs
        )
    
    def move_card(self, card_id: int, source_bucket_id: int, target_column_id: int) -> Dict:
        """Déplace une carte vers une autre colonne."""
        logging.info(f"Déplacement de la carte {card_id} vers colonne {target_column_id}")
        return self._request(
            "PUT",
            f"/buckets/{source_bucket_id}/cards/{card_id}.json",
            json={"parent": target_column_id}
        )
    
    def complete_card(self, card_id: int, bucket_id: int) -> Dict:
        """Marque une carte comme complétée."""
        logging.info(f"Marquage de la carte {card_id} comme complétée")
        return self._request(
            "POST",
            f"/buckets/{bucket_id}/recordings/{card_id}/status.json",
            json={"completed": True}
        )


# ============================================================================
# Obsidian Parser
# ============================================================================

class ObsidianParser:
    """Parse les fichiers Markdown Obsidian avec frontmatter YAML."""
    
    def __init__(self, tasks_dir: Path):
        self.tasks_dir = tasks_dir
    
    def parse_all_tasks(self) -> List[Task]:
        """Parse toutes les tâches du répertoire."""
        tasks = []
        
        if not self.tasks_dir.exists():
            logging.error(f"Répertoire inexistant: {self.tasks_dir}")
            return tasks
        
        md_files = list(self.tasks_dir.glob("*.md"))
        logging.info(f"Trouvé {len(md_files)} fichiers Markdown")
        
        for filepath in md_files:
            try:
                task = self.parse_task(filepath)
                if task:
                    tasks.append(task)
            except Exception as e:
                logging.warning(f"Erreur lors du parsing de {filepath.name}: {e}")
        
        return tasks
    
    def parse_task(self, filepath: Path) -> Optional[Task]:
        """Parse un fichier Markdown en Task."""
        with open(filepath, "r", encoding="utf-8") as f:
            post = frontmatter.load(f)
        
        # Titre = nom du fichier sans .md, tirets → espaces
        title = filepath.stem.replace("-", " ")
        
        # Extrait les champs du frontmatter
        fm = post.metadata
        
        return Task(
            filepath=filepath,
            title=title,
            status=fm.get("status"),
            priority=fm.get("priority"),
            due=fm.get("due"),
            assigned=fm.get("assigned"),
            project=fm.get("project"),
            created=fm.get("created"),
            updated=fm.get("updated"),
            bc_id=fm.get("bc_id"),
            content=post.content.strip(),
            frontmatter=fm,
        )


# ============================================================================
# Sync Engine
# ============================================================================

class SyncEngine:
    """Moteur de synchronisation Obsidian → Basecamp."""
    
    def __init__(self, api: BasecampAPI, parser: ObsidianParser, dry_run: bool = False):
        self.api = api
        self.parser = parser
        self.dry_run = dry_run
        self.card_table_id = None
        self.columns = {}  # {nom: column_object}
    
    def sync(self, project_id: int):
        """Lance la synchronisation complète."""
        logging.info(f"=== Début de la synchronisation ===")
        
        # 1. Récupère la Card Table du projet
        card_table = self.api.get_card_table(project_id)
        if not card_table:
            logging.error("Impossible de récupérer la Card Table")
            return
        
        self.card_table_id = card_table["id"]
        logging.info(f"Card Table ID: {self.card_table_id}")
        
        # 2. Initialise les colonnes
        self._ensure_columns()
        
        # 3. Parse toutes les tâches Obsidian
        tasks = self.parser.parse_all_tasks()
        logging.info(f"Tâches à synchroniser: {len(tasks)}")
        
        # 4. Synchronise chaque tâche
        stats = {"created": 0, "updated": 0, "moved": 0, "completed": 0, "skipped": 0}
        
        for task in tasks:
            try:
                result = self._sync_task(task)
                stats[result] += 1
            except Exception as e:
                logging.error(f"Erreur sync de '{task.title}': {e}")
                stats["skipped"] += 1
        
        # 5. Résumé
        logging.info(f"=== Synchronisation terminée ===")
        logging.info(f"Créées: {stats['created']}, "
                    f"Mises à jour: {stats['updated']}, "
                    f"Déplacées: {stats['moved']}, "
                    f"Complétées: {stats['completed']}, "
                    f"Ignorées: {stats['skipped']}")
    
    def _ensure_columns(self):
        """Crée les colonnes si elles n'existent pas."""
        existing_columns = self.api.get_columns(self.card_table_id)
        
        # Index par nom
        for col in existing_columns:
            self.columns[col["title"]] = col
        
        logging.info(f"Colonnes existantes: {list(self.columns.keys())}")
        
        # Crée les colonnes manquantes
        for column_name in COLUMN_ORDER:
            if column_name not in self.columns:
                if self.dry_run:
                    logging.info(f"[DRY-RUN] Créerait la colonne '{column_name}'")
                    self.columns[column_name] = {"id": f"dry-run-{column_name}", "title": column_name}
                else:
                    col = self.api.create_column(self.card_table_id, column_name)
                    self.columns[column_name] = col
    
    def _sync_task(self, task: Task) -> str:
        """Synchronise une tâche individuelle."""
        # Détermine la colonne cible
        target_column_name = STATUS_MAPPING.get(task.status, "Backlog")
        target_column = self.columns.get(target_column_name)
        
        if not target_column:
            logging.warning(f"Colonne '{target_column_name}' introuvable pour '{task.title}'")
            return "skipped"
        
        target_column_id = target_column["id"]
        
        # Cas 1: Pas de bc_id → créer la carte
        if not task.bc_id:
            card = self.api.create_card(
                column_id=target_column_id,
                title=task.title,
                content=task.content,
                due_on=task.due,
            )
            
            if not self.dry_run and card and card.get("id"):
                # Écrit bc_id dans le frontmatter
                self._update_frontmatter(task, bc_id=card["id"])
                logging.info(f"✓ Carte créée pour '{task.title}' (bc_id={card['id']})")
            
            return "created"
        
        # Cas 2: bc_id existe → vérifier si déplacement nécessaire
        # On doit récupérer la carte actuelle pour connaître sa colonne
        # Pour simplifier, on assume qu'on doit toujours vérifier le statut
        
        # Si status = done/cancelled → compléter
        if task.status in ["done", "cancelled"]:
            self.api.complete_card(card_id=int(task.bc_id), bucket_id=self.card_table_id)
            return "completed"
        
        # Sinon, on peut déplacer si nécessaire
        # Note: pour savoir si un move est nécessaire, il faudrait récupérer la carte
        # et vérifier sa colonne actuelle. Pour simplifier, on fait un move systématique
        # qui ne coûte rien si la carte est déjà dans la bonne colonne.
        
        self.api.move_card(
            card_id=int(task.bc_id),
            source_bucket_id=self.card_table_id,
            target_column_id=target_column_id,
        )
        
        return "moved"
    
    def _update_frontmatter(self, task: Task, bc_id: int):
        """Ajoute bc_id au frontmatter d'un fichier Obsidian."""
        if self.dry_run:
            logging.info(f"[DRY-RUN] Ajouterait bc_id={bc_id} à {task.filepath.name}")
            return
        
        with open(task.filepath, "r", encoding="utf-8") as f:
            post = frontmatter.load(f)
        
        post.metadata["bc_id"] = bc_id
        
        with open(task.filepath, "w", encoding="utf-8") as f:
            f.write(frontmatter.dumps(post))
        
        logging.debug(f"Frontmatter mis à jour: {task.filepath.name}")


# ============================================================================
# CLI & Main
# ============================================================================

def load_config(config_path: Path) -> Dict[str, Any]:
    """Charge la configuration depuis sync-config.json."""
    if not config_path.exists():
        return {}
    
    with open(config_path, "r") as f:
        return json.load(f)


def load_oauth_token(token_path: Path) -> str:
    """Charge le token OAuth depuis oauth_tokens.json."""
    if not token_path.exists():
        logging.error(f"Fichier token introuvable: {token_path}")
        sys.exit(1)
    
    with open(token_path, "r") as f:
        data = json.load(f)
    
    token = data.get("basecamp", {}).get("accessToken")
    if not token:
        logging.error("Token Basecamp absent dans oauth_tokens.json")
        sys.exit(1)
    
    return token


def main():
    parser = argparse.ArgumentParser(
        description="Synchronise les tâches Obsidian vers Basecamp Card Table"
    )
    parser.add_argument(
        "--project",
        type=str,
        help="ID ou nom du projet Basecamp (ex: 'Pilotage' ou '12345678')",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path(__file__).parent / "sync-config.json",
        help="Chemin vers sync-config.json",
    )
    parser.add_argument(
        "--tasks-dir",
        type=Path,
        default=Path.home() / "Obsidian/Expanse/Efforts/Tasks",
        help="Répertoire des tâches Obsidian",
    )
    parser.add_argument(
        "--token-file",
        type=Path,
        default=Path(__file__).parent.parent / "oauth_tokens.json",
        help="Chemin vers oauth_tokens.json",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Mode dry-run: affiche ce qui serait fait sans l'exécuter",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Active le mode verbose (DEBUG)",
    )
    
    args = parser.parse_args()
    
    # Configure logging
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    
    if args.dry_run:
        logging.info("🔍 Mode DRY-RUN activé")
    
    # Charge config
    config = load_config(args.config)
    
    # Détermine le projet
    project_input = args.project or config.get("project")
    if not project_input:
        logging.error("Aucun projet spécifié (--project ou sync-config.json)")
        sys.exit(1)
    
    # Charge le token OAuth
    access_token = load_oauth_token(args.token_file)
    
    # Init API client
    api = BasecampAPI(access_token=access_token, dry_run=args.dry_run)
    
    # Résout le projet (ID ou nom)
    if project_input.isdigit():
        project_id = int(project_input)
    else:
        project = api.get_project_by_name(project_input)
        if not project:
            logging.error(f"Projet '{project_input}' introuvable")
            sys.exit(1)
        project_id = project["id"]
        logging.info(f"Projet trouvé: {project['name']} (ID={project_id})")
    
    # Init parser Obsidian
    obsidian_parser = ObsidianParser(tasks_dir=args.tasks_dir)
    
    # Init sync engine
    sync_engine = SyncEngine(api=api, parser=obsidian_parser, dry_run=args.dry_run)
    
    # Lance la sync
    try:
        sync_engine.sync(project_id=project_id)
    except KeyboardInterrupt:
        logging.info("\nInterrompu par l'utilisateur")
        sys.exit(0)
    except Exception as e:
        logging.exception(f"Erreur fatale: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
