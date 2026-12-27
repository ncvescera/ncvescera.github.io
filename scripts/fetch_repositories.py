"""Save the details of the repositories in _data/projects.yml to _data/generated/repositories.json.

A repository that does not exist or is private is skipped with a warning.
Any other failure exits with 1, so a half-empty Projects page is never published.
"""

import json
import os
import sys
import time
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parent.parent
PROJECTS = ROOT / "_data" / "projects.yml"
OUTPUT = ROOT / "_data" / "generated" / "repositories.json"
API = os.getenv("GITHUB_API_URL", "https://api.github.com")


def annotate(level, message):
    """Print a message that GitHub Actions also shows on the run's summary page."""
    print(f"::{level}::{message}" if os.getenv("GITHUB_ACTIONS") else f"{level}: {message}")


def get_repository(session, full_name):
    """Return GitHub's description of a repository, or None if there is no such public one."""
    problem = ""
    for attempt in range(3):
        if attempt:
            time.sleep(3 * attempt)
        try:
            response = session.get(f"{API}/repos/{full_name}", timeout=30)
        except requests.RequestException as error:
            problem = type(error).__name__
            continue
        if response.status_code == 404:
            return None
        if response.status_code == 200:
            return response.json()
        problem = f"HTTP {response.status_code}"
        if response.status_code < 500:
            break  # trying again will not help
    annotate("error", f"GitHub did not return {full_name} ({problem}).")
    sys.exit(1)


def main():
    config = yaml.safe_load((ROOT / "_config.yml").read_text(encoding="utf-8"))
    projects = yaml.safe_load(PROJECTS.read_text(encoding="utf-8")) or []
    username = str(config.get("github_username") or "").strip()

    session = requests.Session()
    session.headers["Accept"] = "application/vnd.github+json"
    if os.getenv("GITHUB_TOKEN"):
        session.headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"

    repositories = []
    for project in projects:
        repo = str(project["repo"]).strip()
        if "/" not in repo and not username:
            sys.exit('Set "github_username" in _config.yml to your username to list your own repositories.')
        full_name = repo if "/" in repo else f"{username}/{repo}"
        data = get_repository(session, full_name)
        if data is None or data.get("private"):
            annotate("warning", f"{full_name} is missing or private, so it is not on the Projects page.")
            continue
        homepage = (data.get("homepage") or "").strip()
        if homepage and not homepage.startswith(("http://", "https://")):
            homepage = f"https://{homepage}"
        repositories.append({
            "repo": project["repo"],
            "name": data["name"],
            "url": data["html_url"],
            "description": data.get("description"),
            "homepage": homepage or None,
            "language": data.get("language"),
            "topics": data.get("topics", []),
            "stars": data.get("stargazers_count", 0),
            "pushed_at": data.get("pushed_at"),
            "archived": data.get("archived", False),
        })

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(repositories, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {len(repositories)} of {len(projects)} repositories.")


if __name__ == "__main__":
    main()
