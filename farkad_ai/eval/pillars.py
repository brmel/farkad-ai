from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from farkad_ai.extraction.port import Finding
from farkad_ai.prompts import topic_words, worked_example


class Drink(StrEnum):
    water = "water"
    tea = "tea"
    coffee = "coffee"
    other = "other"


class Activity(StrEnum):
    walk = "walk"
    run = "run"
    cycle = "cycle"
    swim = "swim"
    strength = "strength"
    other = "other"


class Rest(StrEnum):
    night = "night"
    nap = "nap"


class SupplementKind(StrEnum):
    vitamin = "vitamin"
    mineral = "mineral"
    performance = "performance"
    other = "other"


class RecoveryKind(StrEnum):
    sauna = "sauna"
    cold_plunge = "cold_plunge"
    breathwork = "breathwork"
    other = "other"


class Entry(BaseModel):
    model_config = ConfigDict(extra="forbid")


class WaterEntry(Entry):
    category: Drink
    count: float | None = Field(default=None, description="How many glasses, cups or bottles")
    volume_ml: float | None = Field(default=None, description="Volume drunk in millilitres")


class FoodEntry(Entry):
    name: str | None = Field(default=None, description="What was eaten, in the user's words")
    count: float | None = Field(default=None, description="How many pieces or servings")


class ExerciseEntry(Entry):
    category: Activity
    duration_minutes: float | None = None
    distance_m: float | None = Field(default=None, description="Distance in metres")


class SleepEntry(Entry):
    category: Rest
    duration_minutes: float | None = None


class SupplementEntry(Entry):
    category: SupplementKind
    name: str | None = None


class DrugEntry(Entry):
    name: str | None = None
    dose_mg: float | None = Field(default=None, description="One dose in milligrams")


class RecoveryEntry(Entry):
    category: RecoveryKind
    duration_minutes: float | None = None


type Review = Callable[[Mapping[str, object]], Iterable[Finding]]

_SHORT_NIGHT_MINUTES = 360


def _nothing_to_review(entry: Mapping[str, object]) -> Iterable[Finding]:
    return ()


def _a_short_night(entry: Mapping[str, object]) -> Iterable[Finding]:
    match entry:
        case {"category": Rest.night, "duration_minutes": float(minutes)} if (
            minutes < _SHORT_NIGHT_MINUTES
        ):
            return (Finding(field="duration_minutes", reason="a short night"),)
        case _:
            return ()


@dataclass(frozen=True, slots=True)
class ExamplePillar:
    """What a consumer supplies for one pillar: small on purpose."""

    pillar: str
    title: str
    guidance: str
    examples: str
    entry_schema: type[BaseModel]
    reviewed_by: Review
    label_fields: frozenset[str] = frozenset()

    def review(self, entry: Mapping[str, object]) -> Iterable[Finding]:
        return self.reviewed_by(entry)


def _example(
    pillar: str, entry_schema: type[BaseModel], reviewed_by: Review = _nothing_to_review
) -> ExamplePillar:
    words = topic_words(pillar)
    return ExamplePillar(
        pillar,
        words["title"],
        words["guidance"],
        worked_example(pillar),
        entry_schema,
        reviewed_by,
    )


EXAMPLE_PILLARS: tuple[ExamplePillar, ...] = (
    _example("food", FoodEntry),
    _example("water", WaterEntry),
    _example("exercise", ExerciseEntry),
    _example("sleep", SleepEntry, _a_short_night),
    _example("supplements", SupplementEntry),
    _example("drugs", DrugEntry),
    _example("recovery", RecoveryEntry),
)

EXAMPLE_CATALOGUE: Mapping[str, str] = {
    each.pillar: topic_words(each.pillar)["intent"] for each in EXAMPLE_PILLARS
}
