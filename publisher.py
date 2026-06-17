"""publisher.py — publie la leçon sur le site GitHub Pages (dossier docs/).

Architecture « site qui se met à jour tout seul » :
- une page par jour : docs/days/day-XX.html
- un manifeste docs/data/manifest.json (liste des jours publiés)
- la page d'accueil docs/index.html est REGÉNÉRÉE à chaque publication, avec la
  leçon du jour en vedette + l'archive de tous les jours.

Interface stable : publish(day, lesson, meta) -> url
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict

from jinja2 import Environment, FileSystemLoader, select_autoescape

from models import Lesson

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
DAYS_DIR = DOCS / "days"
DATA_DIR = DOCS / "data"
MANIFEST = DATA_DIR / "manifest.json"

# Base de l'URL publique (ex. https://user.github.io/jlpt-n5-coach).
# Fournie par le workflow ; sinon liens relatifs pour un test local.
SITE_BASE_URL = os.environ.get("SITE_BASE_URL", "").rstrip("/")

_env = Environment(
    loader=FileSystemLoader(str(ROOT / "templates")),
    autoescape=select_autoescape(["html"]),
    trim_blocks=True,
    lstrip_blocks=True,
)


def _load_manifest() -> Dict[str, Any]:
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {"days": []}


def _save_manifest(manifest: Dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _upsert_day(manifest: Dict[str, Any], record: Dict[str, Any]) -> Dict[str, Any]:
    days = [d for d in manifest.get("days", []) if d["day"] != record["day"]]
    days.append(record)
    days.sort(key=lambda d: d["day"])
    manifest["days"] = days
    return manifest


def _render_index(manifest: Dict[str, Any], total_days: int) -> None:
    days = manifest.get("days", [])
    featured = max(days, key=lambda d: d["day"]) if days else None
    template = _env.get_template("index.html")
    html = template.render(
        days=sorted(days, key=lambda d: d["day"], reverse=True),
        featured=featured,
        published_count=len(days),
        total_days=total_days,
    )
    (DOCS / "index.html").write_text(html, encoding="utf-8")


def publish(day: int, lesson: Lesson, meta: Dict[str, Any]) -> str:
    """Écrit la page du jour, met à jour le manifeste, régénère l'accueil.

    meta attend : date (str), day_number (int), total_days (int).
    Renvoie l'URL (absolue si SITE_BASE_URL est défini, sinon relative).
    """
    DAYS_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS / ".nojekyll").touch()  # désactive Jekyll sur GitHub Pages

    filename = f"day-{day:02d}.html"
    total_days = int(meta.get("total_days", day))

    # 1) Page du jour
    day_template = _env.get_template("day.html")
    page_html = day_template.render(
        lesson=lesson,
        day=day,
        date=meta.get("date", ""),
        total_days=total_days,
        prev_day=day - 1 if day > 1 else None,
        next_day=day + 1 if day < total_days else None,
    )
    (DAYS_DIR / filename).write_text(page_html, encoding="utf-8")

    # 2) Manifeste
    manifest = _load_manifest()
    manifest = _upsert_day(
        manifest,
        {
            "day": day,
            "title": lesson.lesson_title,
            "theme": meta.get("theme", lesson.lesson_title),
            "date": meta.get("date", ""),
            "minutes": lesson.estimated_minutes,
            "path": f"days/{filename}",
        },
    )
    _save_manifest(manifest)

    # 3) Accueil régénérée
    _render_index(manifest, total_days)

    rel = f"days/{filename}"
    return f"{SITE_BASE_URL}/{rel}" if SITE_BASE_URL else rel
