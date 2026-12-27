import asyncio
from collections.abc import Mapping
from datetime import time

import pytest
from pydantic import BaseModel

from farkad_ai.extraction.port import Finding
from farkad_ai.models.port import (
    Completion,
    ModelTier,
    ModelUnavailableError,
    PipelineStep,
    Prompt,
    Unavailability,
)
from farkad_ai.pipeline.engine import TwoPassCaptureEngine
from farkad_ai.pipeline.port import CaptureRequest, Logged
from farkad_ai.routing.pass_one import Mention
from farkad_ai.routing.port import NothingToLog, NothingToLogReason
from farkad_ai.stated_time import PartOfDay, StatedTime, TimeHint
from tests.support import HEADLINE, HEADLINE_LANGUAGES, AnswersByStep, Tracked, routing_answer

pytestmark = pytest.mark.anyio

CATALOGUE = {"water": "tracks water intake", "food": "logs meals"}
WATER = Tracked("water", title="Water", guidance="Count the glasses.", examples='"a glass" → 1')


def heard(*said: tuple[str, str], states_a_lasting_fact: bool = False) -> dict[str, object]:
    return routing_answer(
        *(Mention(pillar=pillar, said=words) for pillar, words in said),
        is_health_related=bool(said),
        states_a_lasting_fact=states_a_lasting_fact,
    )


def entries(*items: str | None) -> dict[str, object]:
    return {"entries": [{"pillar": "water", "item": item} for item in items]}


class RefusesToHear(AnswersByStep):
    def __init__(self, refused: str, **answers: dict[str, object]) -> None:
        super().__init__(**answers)
        self._refused = refused

    async def complete[T: BaseModel](
        self, prompt: Prompt, *, schema: type[T], tier: ModelTier
    ) -> Completion[T]:
        if prompt.utterance == self._refused:
            raise ModelUnavailableError(tier, "model", Unavailability.provider_refused, "detail")
        return await super().complete(prompt, schema=schema, tier=tier)


class BreaksOnExtraction(AnswersByStep):
    async def complete[T: BaseModel](
        self, prompt: Prompt, *, schema: type[T], tier: ModelTier
    ) -> Completion[T]:
        if prompt.step is PipelineStep.extraction:
            raise KeyError("entries")
        return await super().complete(prompt, schema=schema, tier=tier)


class Overlapping(AnswersByStep):
    def __init__(self, **answers: Mapping[str, object] | Unavailability) -> None:
        super().__init__(**answers)
        self._in_flight = 0
        self.most_at_once = 0

    async def complete[T: BaseModel](
        self, prompt: Prompt, *, schema: type[T], tier: ModelTier
    ) -> Completion[T]:
        self._in_flight += 1
        self.most_at_once = max(self.most_at_once, self._in_flight)
        try:
            await asyncio.sleep(0)
            return await super().complete(prompt, schema=schema, tier=tier)
        finally:
            self._in_flight -= 1


async def captured(model: AnswersByStep, *tracked: Tracked) -> Logged | NothingToLog:
    return await TwoPassCaptureEngine(
        model, CATALOGUE, headline_languages=HEADLINE_LANGUAGES
    ).capture(CaptureRequest(tracked=tracked, text="said"))


async def test_each_tracked_pillar_named_comes_back_with_its_entries() -> None:
    model = AnswersByStep(routing=heard(("water", "a glass")), extraction=entries("glass"))

    outcome = await captured(model, WATER)

    assert isinstance(outcome, Logged)
    assert outcome.routes == frozenset({"water"})
    assert [entry.values for entry in outcome.extracted[0].entries] == [
        {"pillar": "water", "item": "glass"}
    ]
    assert outcome.refused == ()
    assert outcome.heard.headline == HEADLINE
    assert [usage.step for usage in outcome.usages] == ["routing", "extraction"]


async def test_each_briefing_reaches_its_own_call_alone() -> None:
    model = AnswersByStep(routing=heard(("water", "a glass")), extraction=entries("glass"))

    await TwoPassCaptureEngine(model, CATALOGUE, headline_languages=HEADLINE_LANGUAGES).capture(
        CaptureRequest(
            tracked=(WATER,), text="said", routing_briefing="A photo.", extraction_briefing="Vegan."
        )
    )

    told = {prompt.step: prompt.instructions for prompt, _ in model.asked}
    assert "A photo." in told[PipelineStep.routing]
    assert "Vegan." not in told[PipelineStep.routing]
    assert "Vegan." in told[PipelineStep.extraction]
    assert "A photo." not in told[PipelineStep.extraction]


async def test_the_pillars_a_capture_names_are_extracted_at_the_same_time() -> None:
    model = Overlapping(
        routing=heard(("water", "a glass"), ("food", "an egg")), extraction=entries("glass")
    )

    await captured(model, WATER, Tracked("food"))

    assert model.most_at_once == 2


async def test_a_lasting_fact_stated_beside_a_log_is_reported_with_it() -> None:
    model = AnswersByStep(
        routing=heard(("water", "a glass"), states_a_lasting_fact=True),
        extraction=entries("glass"),
    )

    outcome = await captured(model, WATER)

    assert isinstance(outcome, Logged) and outcome.heard.states_a_lasting_fact


async def test_the_specialist_is_asked_only_what_its_pillar_records() -> None:
    model = AnswersByStep(
        routing=heard(("water", "a glass"), ("food", "an egg")), extraction=entries("glass")
    )

    outcome = await captured(model, WATER)

    assert isinstance(outcome, Logged) and outcome.untracked == frozenset({"food"})
    asked = [prompt for prompt, _ in model.asked if prompt.step is PipelineStep.extraction]
    assert [prompt.utterance for prompt in asked] == ["a glass"]
    assert asked[0].instructions.startswith("Extract every Water entry")
    assert (
        "Count the glasses." in asked[0].instructions and '"a glass" → 1' in asked[0].instructions
    )


async def test_an_entry_that_holds_nothing_is_dropped_and_findings_stay_on_theirs() -> None:
    flagged = Tracked("water", flagged=(Finding(field="item", reason="implausible"),))
    model = AnswersByStep(routing=heard(("water", "a glass")), extraction=entries(None, "glass"))

    outcome = await captured(model, flagged)

    assert isinstance(outcome, Logged)
    (entry,) = outcome.extracted[0].entries
    assert entry.values["item"] == "glass" and [f.field for f in entry.findings] == ["item"]


async def test_which_fields_only_label_an_entry_is_the_pillars_to_declare() -> None:
    labelled_by_item = Tracked("water", label_fields=frozenset({"pillar", "item"}))
    model = AnswersByStep(routing=heard(("water", "a glass")), extraction=entries("glass"))

    outcome = await captured(model, labelled_by_item)

    assert isinstance(outcome, Logged) and outcome.extracted[0].entries == ()


async def test_a_refused_pillar_is_reported_with_why_and_the_other_keeps_its_entries() -> None:
    model = RefusesToHear(
        "an egg",
        routing=heard(("water", "a glass"), ("food", "an egg")),
        extraction=entries("glass"),
    )

    outcome = await captured(model, WATER, Tracked("food"))

    assert isinstance(outcome, Logged)
    assert [(r.pillar, r.because) for r in outcome.refused] == [
        ("food", Unavailability.provider_refused)
    ]
    assert [
        (extracted.pillar, [entry.values["item"] for entry in extracted.entries])
        for extracted in outcome.extracted
    ] == [("water", ["glass"])]


async def test_the_answers_a_refused_pillar_was_paid_for_are_counted() -> None:
    model = AnswersByStep(
        routing=heard(("water", "a glass")), extraction=Unavailability.output_did_not_parse
    )

    outcome = await captured(model, WATER)

    assert isinstance(outcome, Logged) and outcome.extracted == ()
    assert [usage.step for usage in outcome.usages] == ["routing", "extraction", "extraction"]


async def test_a_bug_in_a_specialist_is_raised_not_reported_as_refused() -> None:
    model = BreaksOnExtraction(routing=heard(("water", "a glass")))

    with pytest.raises(KeyError):
        await captured(model, WATER)


async def test_a_capture_naming_no_tracked_pillar_logs_nothing() -> None:
    model = AnswersByStep(routing=heard(("food", "an egg")))

    outcome = await captured(model, WATER)

    assert isinstance(outcome, NothingToLog)
    assert outcome.reason is NothingToLogReason.no_enabled_pillar


async def test_each_entry_keeps_the_time_said_about_it_alone() -> None:
    said_at = [
        {"pillar": "water", "item": "glass", "when": {"day_offset": 0, "clock": "10:00"}},
        {"pillar": "water", "item": "glass", "when": {"day_offset": 0, "clock": "11:30"}},
        {"pillar": "water", "item": "glass", "when": None},
    ]
    model = AnswersByStep(routing=heard(("water", "a glass")), extraction={"entries": said_at})

    outcome = await captured(model, WATER)

    assert isinstance(outcome, Logged)
    assert [entry.stated_time for entry in outcome.extracted[0].entries] == [
        StatedTime(day_offset=0, time_of_day=time(10, 0)),
        StatedTime(day_offset=0, time_of_day=time(11, 30)),
        None,
    ]
    assert all("when" not in entry.values for entry in outcome.extracted[0].entries)


@pytest.mark.parametrize(
    ("hint", "time_of_day"),
    [
        (TimeHint(day_offset=0, part_of_day=PartOfDay.afternoon), PartOfDay.afternoon),
        (
            TimeHint(day_offset=0, clock=time(18, 0), part_of_day=PartOfDay.evening),
            time(18, 0),
        ),
        (TimeHint(day_offset=-1), None),
    ],
)
def test_the_consumer_is_given_the_hour_said_else_the_part_of_the_day_said(
    hint: TimeHint, time_of_day: time | PartOfDay | None
) -> None:
    stated = hint.stated()
    assert stated is not None and stated.time_of_day == time_of_day


def test_today_with_no_hour_states_no_time() -> None:
    assert TimeHint(day_offset=0).stated() is None


def test_a_stated_time_names_a_day_only_when_it_is_not_today() -> None:
    assert not StatedTime(day_offset=0, time_of_day=time(15, 0)).names_a_day
    assert StatedTime(day_offset=-1, time_of_day=time(15, 0)).names_a_day
