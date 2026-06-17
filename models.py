"""Schémas Pydantic : valident le JSON renvoyé par Claude (cf. §7 du brief).

Toute la sortie du générateur passe par `Lesson.model_validate(...)`, ce qui
garantit que le reste du pipeline (publication, email) travaille sur des
données propres et complètes.
"""

from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class VocabItem(BaseModel):
    jp: str
    romaji: str
    fr: str
    example_jp: str = ""
    example_fr: str = ""


class GrammarPoint(BaseModel):
    point: str
    explanation_fr: str
    examples: List[str] = Field(default_factory=list)


class KanjiItem(BaseModel):
    char: str
    readings: str
    meaning_fr: str


class Exercise(BaseModel):
    q: str
    type: Literal["qcm", "texte", "association"]
    choices: List[str] = Field(default_factory=list)
    answer: str
    explanation_fr: str = ""


class Lesson(BaseModel):
    lesson_title: str
    intro: str
    vocab: List[VocabItem] = Field(default_factory=list)
    grammar_points: List[GrammarPoint] = Field(default_factory=list)
    kanji: List[KanjiItem] = Field(default_factory=list)
    exercises: List[Exercise] = Field(default_factory=list)
    estimated_minutes: int = 12


class CurriculumEntry(BaseModel):
    """Une journée du programme N5 (fichier curriculum.json)."""

    day: int
    theme: str
    objectives: List[str] = Field(default_factory=list)
    vocab: List[str] = Field(default_factory=list)
    grammar: List[str] = Field(default_factory=list)
    kanji: List[str] = Field(default_factory=list)
    review_of_days: List[int] = Field(default_factory=list)
