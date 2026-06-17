"""main.py — orchestration du flux quotidien (cf. §4 du brief).

1. Calcule le numéro du jour depuis START_DATE (progression stateless, §5).
2. Charge l'entrée curriculum du jour + les jours à réviser.
3. Génère la leçon via Claude (JSON validé).
4. Publie la page d'exercices sur le site GitHub Pages.
5. (optionnel) Envoie l'email.
6. Logge proprement ; sort en erreur si échec.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import sys
from pathlib import Path
from typing import Dict, List
from zoneinfo import ZoneInfo

from models import CurriculumEntry
import generator
import publisher
import mailer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("jlpt-n5-coach")

ROOT = Path(__file__).resolve().parent
CURRICULUM_PATH = ROOT / "curriculum.json"
TOKYO = ZoneInfo("Asia/Tokyo")


def load_curriculum() -> List[CurriculumEntry]:
    raw = json.loads(CURRICULUM_PATH.read_text(encoding="utf-8"))
    entries = [CurriculumEntry.model_validate(e) for e in raw]
    entries.sort(key=lambda e: e.day)
    return entries


def compute_day_number(start_date: dt.date, today: dt.date) -> int:
    return (today - start_date).days + 1


def get_entry(entries: List[CurriculumEntry], day: int) -> CurriculumEntry:
    for e in entries:
        if e.day == day:
            return e
    raise KeyError(f"Aucune entrée de curriculum pour le jour {day}.")


def main() -> int:
    start_raw = os.environ.get("START_DATE", "2026-06-18")
    try:
        start_date = dt.date.fromisoformat(start_raw)
    except ValueError:
        log.error("START_DATE invalide : %r (format attendu AAAA-MM-JJ)", start_raw)
        return 1

    today = dt.datetime.now(TOKYO).date()
    day_number = compute_day_number(start_date, today)
    log.info("Date Tokyo=%s | START_DATE=%s | jour=%d", today, start_date, day_number)

    entries = load_curriculum()
    total_days = max(e.day for e in entries)

    if day_number < 1:
        log.warning("Le programme commence le %s — rien à faire aujourd'hui.", start_date)
        return 0
    if day_number > total_days:
        log.info("Programme terminé (jour %d > %d). 🎉 Otsukaresama !", day_number, total_days)
        return 0

    entry = get_entry(entries, day_number)
    review_entries = [e for e in entries if e.day in set(entry.review_of_days)]
    log.info("Jour %d — %s", entry.day, entry.theme)

    # Idempotence : si la page existe déjà et qu'on ne force pas, on s'arrête.
    page = publisher.DAYS_DIR / f"day-{day_number:02d}.html"
    if page.exists() and os.environ.get("FORCE_REGEN", "false").lower() != "true":
        log.info("Page %s déjà publiée — rien à régénérer (FORCE_REGEN=true pour forcer).", page.name)
        return 0

    log.info("Génération de la leçon via Claude…")
    lesson = generator.generate_lesson(entry, review_entries)
    log.info("Leçon générée : « %s » (%d exos)", lesson.lesson_title, len(lesson.exercises))

    meta: Dict[str, object] = {
        "date": today.isoformat(),
        "day_number": day_number,
        "total_days": total_days,
        "theme": entry.theme,
    }

    url = publisher.publish(day_number, lesson, meta)
    log.info("Page publiée : %s", url)

    if mailer.send_lesson_email(lesson, url, meta):
        log.info("Email envoyé à %s", os.environ.get("RECIPIENT_EMAIL"))
    else:
        log.info("Email désactivé (SEND_EMAIL≠true ou clés absentes) — site seul.")

    log.info("✅ Jour %d terminé.", day_number)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # échouer proprement + trace pour les logs CI
        log.exception("❌ Échec du flux quotidien")
        sys.exit(1)
