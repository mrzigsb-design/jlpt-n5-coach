"""mailer.py — notification email OPTIONNELLE via Resend.

L'utilisateur préfère consulter le site, donc l'email est désactivé par défaut.
Il s'active uniquement si SEND_EMAIL=true ET que les clés sont présentes — un
seul mail/jour, jamais de spam.
"""

from __future__ import annotations

import os
from typing import Any, Dict

from jinja2 import Environment, FileSystemLoader, select_autoescape

from models import Lesson

from pathlib import Path

ROOT = Path(__file__).resolve().parent

_env = Environment(
    loader=FileSystemLoader(str(ROOT / "templates")),
    autoescape=select_autoescape(["html"]),
    trim_blocks=True,
    lstrip_blocks=True,
)


def email_enabled() -> bool:
    return (
        os.environ.get("SEND_EMAIL", "false").lower() == "true"
        and bool(os.environ.get("RESEND_API_KEY"))
        and bool(os.environ.get("RECIPIENT_EMAIL"))
        and bool(os.environ.get("SENDER_EMAIL"))
    )


def send_lesson_email(lesson: Lesson, url: str, meta: Dict[str, Any]) -> bool:
    """Envoie l'email du jour. Renvoie True si envoyé, False si désactivé/sauté."""
    if not email_enabled():
        return False

    import resend  # importé tardivement pour rester optionnel

    resend.api_key = os.environ["RESEND_API_KEY"]

    template = _env.get_template("email.html")
    html = template.render(
        lesson=lesson,
        url=url,
        day=meta.get("day_number"),
        total_days=meta.get("total_days"),
    )

    resend.Emails.send(
        {
            "from": os.environ["SENDER_EMAIL"],
            "to": os.environ["RECIPIENT_EMAIL"],
            "subject": f"🇯🇵 Jour {meta.get('day_number')}/N5 — {lesson.lesson_title}",
            "html": html,
        }
    )
    return True
