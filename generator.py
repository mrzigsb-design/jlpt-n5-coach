"""generator.py — appelle l'API Claude et renvoie une Lesson validée.

Stratégie (cf. §7) :
- system prompt « prof de japonais N5 » + l'entrée de curriculum du jour ;
- on EXIGE du JSON strict (rien autour), puis on parse + valide via Pydantic ;
- en cas d'échec de parsing/validation, on relance UNE fois avec un rappel.
"""

from __future__ import annotations

import json
import os
import re
from typing import List

from anthropic import Anthropic

from models import CurriculumEntry, Lesson

DEFAULT_MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-6")

SYSTEM_PROMPT = """\
Tu es un professeur de japonais expérimenté qui prépare un débutant complet au \
JLPT N5. Tu rédiges une micro-leçon quotidienne en FRANÇAIS, claire et motivante.

Règles impératives :
- Niveau STRICTEMENT N5. Aucun contenu hors-programme N5.
- Ne réintroduis QUE ce qui a déjà été vu (révisions espacées) en t'appuyant sur \
le thème du jour et la liste des jours à réviser fournie.
- Toujours fournir romaji + traduction française (le lecteur est débutant).
- Les exercices ont un corrigé séparé : champ "answer" + "explanation_fr".
- Vise environ 10 à 15 minutes de travail.
- Réponds UNIQUEMENT avec un objet JSON valide, sans texte ni balises autour.

Schéma JSON attendu (respecte exactement les clés) :
{
  "lesson_title": "string",
  "intro": "2-3 phrases de cadrage motivant",
  "vocab": [{"jp":"","romaji":"","fr":"","example_jp":"","example_fr":""}],
  "grammar_points": [{"point":"","explanation_fr":"","examples":[""]}],
  "kanji": [{"char":"","readings":"","meaning_fr":""}],
  "exercises": [{"q":"","type":"qcm|texte|association","choices":[""],"answer":"","explanation_fr":""}],
  "estimated_minutes": 12
}
Pour les exercices de type "texte" ou "association", "choices" peut être une liste vide.
Fournis 5 à 8 exercices variés.
"""


def _build_user_prompt(entry: CurriculumEntry, review_entries: List[CurriculumEntry]) -> str:
    payload = {
        "jour": entry.day,
        "theme_du_jour": entry.theme,
        "objectifs": entry.objectives,
        "vocabulaire_a_introduire": entry.vocab,
        "grammaire_a_introduire": entry.grammar,
        "kanji_a_introduire": entry.kanji,
        "revisions_des_jours": [
            {"jour": r.day, "theme": r.theme} for r in review_entries
        ],
    }
    return (
        "Voici l'entrée de curriculum du jour. Construis la leçon N5 correspondante "
        "en respectant le schéma JSON.\n\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
    )


def _extract_json(text: str) -> dict:
    """Récupère un objet JSON même si le modèle l'a entouré de texte/balises."""
    text = text.strip()
    # Retire d'éventuelles clôtures ```json ... ```
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1)
    # À défaut, prend du premier { au dernier }.
    if not text.startswith("{"):
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end != -1:
            text = text[start : end + 1]
    return json.loads(text)


def generate_lesson(
    entry: CurriculumEntry,
    review_entries: List[CurriculumEntry] | None = None,
    *,
    model: str = DEFAULT_MODEL,
    client: Anthropic | None = None,
) -> Lesson:
    """Appelle Claude et renvoie une Lesson validée (1 relance si parsing KO)."""
    client = client or Anthropic()  # lit ANTHROPIC_API_KEY dans l'environnement
    review_entries = review_entries or []
    user_prompt = _build_user_prompt(entry, review_entries)

    messages = [{"role": "user", "content": user_prompt}]
    last_error: Exception | None = None

    for attempt in range(2):
        resp = client.messages.create(
            model=model,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=messages,
        )
        raw = "".join(block.text for block in resp.content if block.type == "text")
        try:
            data = _extract_json(raw)
            return Lesson.model_validate(data)
        except Exception as exc:  # parsing ou validation
            last_error = exc
            # Pour la relance : on remontre la sortie fautive et on rappelle la règle.
            messages = [
                {"role": "user", "content": user_prompt},
                {"role": "assistant", "content": raw},
                {
                    "role": "user",
                    "content": (
                        "Ta réponse n'était pas un JSON valide conforme au schéma "
                        f"(erreur : {exc}). Renvoie UNIQUEMENT l'objet JSON corrigé, "
                        "sans aucun texte autour."
                    ),
                },
            ]

    raise RuntimeError(f"Échec de génération JSON après 2 tentatives : {last_error}")
