#!/usr/bin/env python3
"""Liste tous les projets Basecamp disponibles."""

import json
import sys
from pathlib import Path
import requests
import time

ACCOUNT_ID = "6080255"
API_BASE = f"https://3.basecampapi.com/{ACCOUNT_ID}"
USER_AGENT = "OpenClaw Sync (luc@undust.co)"

def load_oauth_token(token_path: Path) -> str:
    """Charge le token OAuth depuis oauth_tokens.json."""
    if not token_path.exists():
        print(f"❌ Fichier token introuvable: {token_path}")
        sys.exit(1)
    
    with open(token_path, "r") as f:
        data = json.load(f)
    
    token = data.get("basecamp", {}).get("accessToken")
    if not token:
        print("❌ Token Basecamp absent dans oauth_tokens.json")
        sys.exit(1)
    
    return token

def main():
    token_file = Path(__file__).parent.parent / "oauth_tokens.json"
    token = load_oauth_token(token_file)
    
    headers = {
        "Authorization": f"Bearer {token}",
        "User-Agent": USER_AGENT,
    }
    
    print("📋 Récupération des projets Basecamp...\n")
    
    response = requests.get(f"{API_BASE}/projects.json", headers=headers)
    response.raise_for_status()
    
    projects = response.json()
    
    print(f"✓ {len(projects)} projets trouvés:\n")
    
    for project in projects:
        print(f"  ID: {project['id']}")
        print(f"  Nom: {project['name']}")
        print(f"  Description: {project.get('description', '(aucune)')[:60]}")
        print(f"  Créé: {project.get('created_at', 'N/A')[:10]}")
        print(f"  URL: {project.get('app_url', 'N/A')}")
        
        # Vérifie si le projet a une Card Table
        has_card_table = any(
            dock.get("name") == "card_table" 
            for dock in project.get("dock", [])
        )
        print(f"  Card Table: {'✓ Oui' if has_card_table else '✗ Non'}")
        print()

if __name__ == "__main__":
    main()
