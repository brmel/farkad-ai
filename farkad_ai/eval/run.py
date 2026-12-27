from __future__ import annotations

import time
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from functools import partial

from pydantic import BaseModel, ConfigDict, Field

from farkad_ai.eval.scoring import CaptureScore, score_capture
from farkad_ai.extraction.port import TrackedPillar
from farkad_ai.models.port import Model, ModelUnavailableError, Unavailability
from farkad_ai.pipeline.engine import TwoPassCaptureEngine
from farkad_ai.pipeline.port import CaptureEngine, CaptureRequest, Logged, PillarEntries
from farkad_ai.routing.port import NothingToLog


class GoldCase(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    utterance: str
    routes: tuple[str, ...]
    expected: dict[str, tuple[dict[str, object], ...]] = Field(default_factory=dict)
    flags: tuple[str, ...] = ()

    def request(self, tracked: tuple[TrackedPillar, ...]) -> CaptureRequest:
        return CaptureRequest(tracked=tracked, text=self.utterance)


@dataclass(frozen=True, slots=True)
class Scored[Case: GoldCase]:
    case: Case
    score: CaptureScore


async def evaluate[Case: GoldCase](
    model: Model,
    catalogue: Mapping[str, str],
    tracked: tuple[TrackedPillar, ...],
    cases: Iterable[Case],
    *,
    headline_languages: Mapping[str, str],
    routing_rules: tuple[str, ...] = (),
    briefing: str = "",
) -> tuple[Scored[Case], ...]:
    engine = TwoPassCaptureEngine(
        model, catalogue, headline_languages=headline_languages, routing_rules=routing_rules
    )
    return tuple([Scored(case, await _scored(engine, tracked, case, briefing)) for case in cases])


async def _scored(
    engine: CaptureEngine, tracked: tuple[TrackedPillar, ...], case: GoldCase, briefing: str
) -> CaptureScore:
    scored = partial(
        score_capture,
        utterance=case.utterance,
        expected_routes=case.routes,
        expected=case.expected,
        expected_flags=case.flags,
    )
    started = time.perf_counter()
    try:
        outcome = await engine.capture(replace(case.request(tracked), extraction_briefing=briefing))
    except ModelUnavailableError as unavailable:
        if unavailable.because is not Unavailability.output_did_not_parse:
            raise
        return scored(
            elapsed_ms=_milliseconds_since(started),
            heard="",
            routed=(),
            extracted={},
            usages=unavailable.usages,
            unparsed_response_from=unavailable.model,
        )
    elapsed_ms = _milliseconds_since(started)
    match outcome:
        case Logged(routes=routes, extracted=extracted):
            pass
        case NothingToLog():
            routes, extracted = frozenset(), ()
    return scored(
        elapsed_ms=elapsed_ms,
        heard=outcome.heard.transcript,
        headline=outcome.heard.headline,
        routed=sorted(routes),
        extracted={each.pillar: [entry.values for entry in each.entries] for each in extracted},
        usages=outcome.usages,
        flagged=_flags_in(extracted),
    )


def _flags_in(extracted: Iterable[PillarEntries]) -> list[str]:
    return [
        f"{each.pillar}.{finding.field}"
        for each in extracted
        for entry in each.entries
        for finding in entry.findings
    ]


def _milliseconds_since(started: float) -> int:
    return round((time.perf_counter() - started) * 1000)
