"""smoke_test.py — vérifie le rendu du site SANS appeler l'API Claude.

Génère une leçon factice et l'écrit dans docs/ via publisher.publish, puis affiche
les chemins produits. Utile pour prévisualiser index.html / day-XX.html en local.

Usage : python smoke_test.py
"""

from __future__ import annotations

import datetime as dt

import publisher
from models import (
    Exercise,
    GrammarPoint,
    KanjiItem,
    Lesson,
    VocabItem,
)


def fake_lesson(day: int) -> Lesson:
    return Lesson(
        lesson_title=f"Démo — Jour {day} : se présenter en japonais",
        intro="Aujourd'hui on apprend à se présenter. Trois phrases suffisent pour "
        "dire qui tu es. C'est parti, 頑張って！",
        vocab=[
            VocabItem(jp="わたし", romaji="watashi", fr="je / moi",
                      example_jp="わたしは がくせいです。", example_fr="Je suis étudiant."),
            VocabItem(jp="なまえ", romaji="namae", fr="nom / prénom",
                      example_jp="なまえは マランです。", example_fr="Je m'appelle Marin."),
            VocabItem(jp="にほんじん", romaji="nihonjin", fr="Japonais·e"),
        ],
        grammar_points=[
            GrammarPoint(
                point="X は Y です",
                explanation_fr="La structure de base : « X est Y ». は (prononcé wa) "
                "marque le thème, です rend la phrase polie.",
                examples=["わたしは がくせいです。 (Je suis étudiant.)",
                          "たなかさんは せんせいです。 (M. Tanaka est professeur.)"],
            ),
        ],
        kanji=[
            KanjiItem(char="日", readings="にち / ひ", meaning_fr="jour, soleil"),
            KanjiItem(char="本", readings="ほん / もと", meaning_fr="livre, origine"),
        ],
        exercises=[
            Exercise(q="Comment dit-on « je / moi » ?", type="qcm",
                     choices=["あなた", "わたし", "かれ"], answer="わたし",
                     explanation_fr="わたし (watashi) = je/moi."),
            Exercise(q="Traduis : « Je suis étudiant. »", type="texte",
                     answer="わたしは がくせいです。",
                     explanation_fr="X は Y です : わたし + は + がくせい + です."),
        ],
        estimated_minutes=12,
    )


def main() -> None:
    today = dt.date.today()
    for day in (1, 2):
        lesson = fake_lesson(day)
        url = publisher.publish(
            day, lesson,
            {"date": today.isoformat(), "day_number": day, "total_days": 42,
             "theme": "Démo"},
        )
        print(f"Jour {day} → {url}")
    print(f"\nOuvre : {publisher.DOCS / 'index.html'}")


if __name__ == "__main__":
    main()
