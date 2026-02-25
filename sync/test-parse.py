#!/usr/bin/env python3
"""Test du parsing des tâches Obsidian."""

import sys
from pathlib import Path
from dataclasses import dataclass
from typing import Any, Dict, Optional
import frontmatter

# Définitions extraites du script principal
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
    bc_id: Optional[str]
    content: str
    frontmatter: Dict[str, Any]

class ObsidianParser:
    """Parse les fichiers Markdown Obsidian avec frontmatter YAML."""
    
    def __init__(self, tasks_dir: Path):
        self.tasks_dir = tasks_dir
    
    def parse_all_tasks(self):
        """Parse toutes les tâches du répertoire."""
        tasks = []
        
        if not self.tasks_dir.exists():
            print(f"Répertoire inexistant: {self.tasks_dir}")
            return tasks
        
        md_files = list(self.tasks_dir.glob("*.md"))
        print(f"Trouvé {len(md_files)} fichiers Markdown")
        
        for filepath in md_files:
            try:
                task = self.parse_task(filepath)
                if task:
                    tasks.append(task)
            except Exception as e:
                print(f"Erreur lors du parsing de {filepath.name}: {e}")
        
        return tasks
    
    def parse_task(self, filepath: Path):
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

def main():
    tasks_dir = Path.home() / "Obsidian/Expanse/Efforts/Tasks"
    parser = ObsidianParser(tasks_dir)
    
    print(f"📁 Répertoire: {tasks_dir}")
    print(f"📄 Existe: {tasks_dir.exists()}\n")
    
    tasks = parser.parse_all_tasks()
    
    print(f"\n✓ {len(tasks)} tâches parsées\n")
    
    # Affiche un échantillon
    print("📋 Échantillon (10 premières tâches):")
    for task in tasks[:10]:
        print(f"\n• {task.title[:60]}")
        print(f"  Status: {task.status or '(vide)'}")
        print(f"  Priority: {task.priority or '(vide)'}")
        print(f"  Due: {task.due or '(vide)'}")
        print(f"  bc_id: {task.bc_id or '(non syncé)'}")
        print(f"  Content: {len(task.content)} chars")
    
    print(f"\n📊 Distribution complète des statuts ({len(tasks)} tâches):")
    all_statuses = {}
    for task in tasks:
        status = task.status or "none"
        all_statuses[status] = all_statuses.get(status, 0) + 1
    
    for status, count in sorted(all_statuses.items(), key=lambda x: -x[1]):
        column = STATUS_MAPPING.get(status, "Backlog")
        print(f"  {status:15} : {count:3} tâches → Colonne '{column}'")
    
    # Statistiques bc_id
    with_bc_id = sum(1 for t in tasks if t.bc_id)
    print(f"\n📌 Tâches déjà synchronisées (avec bc_id): {with_bc_id}/{len(tasks)}")

if __name__ == "__main__":
    main()
