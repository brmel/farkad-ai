from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel

from farkad_ai.extraction.port import Finding
from farkad_ai.models.port import (
    Completion,
    InputModality,
    Model,
    ModelTier,
    ModelUnavailableError,
    Prompt,
    Unavailability,
    Usage,
)
from farkad_ai.routing.pass_one import Mention


def a_usage(step: StrEnum) -> Usage:
    return Usage(
        step=step,
        model="gemini-2.5-flash-lite",
        prompt_version="v1",
        input_modality=InputModality.text,
        input_tokens=10,
        cached_input_tokens=4,
        output_tokens=5,
        latency_ms=100,
    )


def paid_for(prompt: Prompt, because: Unavailability) -> tuple[Usage, ...]:
    answered = because is Unavailability.output_did_not_parse
    return (a_usage(prompt.step),) if answered else ()


HEADLINE_LANGUAGES = {"en": "English", "fr": "French"}
HEADLINE = {"en": "Two glasses of water", "fr": "Deux verres d'eau"}


def routing_answer(
    *mentions: Mention, is_health_related: bool = True, states_a_lasting_fact: bool = False
) -> dict[str, object]:
    return {
        "language": "en",
        "is_health_related": is_health_related,
        "states_a_lasting_fact": states_a_lasting_fact,
        "mentions": [mention.model_dump() for mention in mentions],
        "headline": HEADLINE,
    }


class ScriptedModel(Model):
    def __init__(self, answer: Mapping[str, object]) -> None:
        self._answer = answer
        self.asked: list[Prompt] = []
        self.schemas: list[type[BaseModel]] = []

    async def complete[T: BaseModel](
        self, prompt: Prompt, *, schema: type[T], tier: ModelTier
    ) -> Completion[T]:
        self.asked.append(prompt)
        self.schemas.append(schema)
        return Completion(value=schema.model_validate(self._answer), usage=a_usage(prompt.step))


class Item(BaseModel):
    pillar: str
    item: str | None = None


@dataclass(frozen=True, slots=True)
class Tracked:
    pillar: str
    title: str = "Items"
    guidance: str = "Record each item."
    examples: str = ""
    entry_schema: type[BaseModel] = Item
    label_fields: frozenset[str] = frozenset({"pillar"})
    flagged: tuple[Finding, ...] = ()

    def review(self, entry: Mapping[str, object]) -> Iterable[Finding]:
        return self.flagged


class AnswersByStep(Model):
    """Answers each step with its own script; an `Unavailability` refuses that step."""

    def __init__(self, **answers: Mapping[str, object] | Unavailability) -> None:
        self._answers = answers
        self.asked: list[tuple[Prompt, ModelTier]] = []

    async def complete[T: BaseModel](
        self, prompt: Prompt, *, schema: type[T], tier: ModelTier
    ) -> Completion[T]:
        self.asked.append((prompt, tier))
        match self._answers[prompt.step.value]:
            case Unavailability() as because:
                raise ModelUnavailableError(
                    tier, f"model-{tier}", because, "detail", usages=paid_for(prompt, because)
                )
            case answer:
                return Completion(value=schema.model_validate(answer), usage=a_usage(prompt.step))
