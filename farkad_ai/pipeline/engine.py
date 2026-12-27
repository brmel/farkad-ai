from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping

from farkad_ai.extraction.extractor import PillarExtractor
from farkad_ai.extraction.port import ExtractionContext, TrackedPillar
from farkad_ai.models.port import Model, ModelUnavailableError, Usage
from farkad_ai.pipeline.port import (
    CaptureEngine,
    CaptureOutcome,
    CaptureRequest,
    Logged,
    PillarEntries,
    PillarRefused,
)
from farkad_ai.routing.port import NothingToLog, Routed
from farkad_ai.routing.router import Router

type _Attempted = tuple[PillarEntries | PillarRefused, tuple[Usage, ...]]

_log = logging.getLogger(__name__)


class TwoPassCaptureEngine(CaptureEngine):
    """Routes a capture once, then extracts each tracked pillar it names, side by side.

    `catalogue` says what each pillar records, tracked or not: `{"water": "tracks water intake"}`.
    """

    def __init__(
        self,
        model: Model,
        catalogue: Mapping[str, str],
        *,
        headline_languages: Mapping[str, str],
        routing_rules: tuple[str, ...] = (),
    ) -> None:
        self._router = Router(
            model, catalogue, headline_languages=headline_languages, rules=routing_rules
        )
        self._extractor = PillarExtractor(model)

    async def capture(self, request: CaptureRequest) -> CaptureOutcome:
        tracked = {pillar.pillar: pillar for pillar in request.tracked}
        routed = await self._router.route(
            frozenset(tracked),
            text=request.text,
            media=request.media,
            briefing=request.routing_briefing,
        )
        match routed:
            case NothingToLog():
                _log.info("nothing to log in this capture", extra={"reason": routed.reason})
                return routed
            case Routed():
                _log.info("routed", extra={"pillars": sorted(routed.routes)})
                return await self._extract(routed, request, tracked)

    async def _extract(
        self, routed: Routed, request: CaptureRequest, tracked: dict[str, TrackedPillar]
    ) -> Logged:
        contexts = [
            ExtractionContext(
                pillar=tracked[pillar],
                transcript=routed.heard.transcript,
                mentions=said,
                media=request.media,
                briefing=request.extraction_briefing,
            )
            for pillar, said in sorted(routed.mentions.items())
        ]
        attempts = await asyncio.gather(
            *(_attempt(self._extractor, context) for context in contexts)
        )
        return _logged(routed, attempts)


def _logged(routed: Routed, attempts: list[_Attempted]) -> Logged:
    outcomes = [outcome for outcome, _ in attempts]
    return Logged(
        heard=routed.heard,
        routes=routed.routes,
        untracked=routed.untracked,
        extracted=tuple(each for each in outcomes if isinstance(each, PillarEntries)),
        refused=tuple(each for each in outcomes if isinstance(each, PillarRefused)),
        usages=(routed.usage, *(usage for _, usages in attempts for usage in usages)),
    )


async def _attempt(extractor: PillarExtractor, context: ExtractionContext) -> _Attempted:
    pillar = context.pillar.pillar
    try:
        result = await extractor.extract(context)
    except ModelUnavailableError as unavailable:
        _log.warning(
            "pillar extraction failed",
            extra={
                "pillar": pillar,
                "model": unavailable.model,
                "because": unavailable.because.value,
            },
        )
        return PillarRefused(pillar=pillar, because=unavailable.because), unavailable.usages
    return PillarEntries(pillar=pillar, entries=result.entries), result.usages
