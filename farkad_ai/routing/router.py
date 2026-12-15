from __future__ import annotations

from collections.abc import Iterable, Mapping

from farkad_ai.models.port import (
    Completion,
    MediaBlob,
    Model,
    ModelTier,
    PipelineStep,
    Prompt,
)
from farkad_ai.prompts import briefed, version_of
from farkad_ai.routing.pass_one import (
    PassOne,
    answer_schemas,
    routing_instructions,
)
from farkad_ai.routing.port import (
    NothingToLog,
    NothingToLogReason,
    PillarSpec,
    Routed,
    RoutingOutcome,
)


class Router:
    def __init__(
        self,
        model: Model,
        catalogue: Iterable[PillarSpec],
        *,
        headline_languages: Mapping[str, str],
        rules: tuple[str, ...] = (),
    ) -> None:
        specs = tuple(catalogue)
        typed, transcribed = answer_schemas(headline_languages)
        self._model = model
        self._known = frozenset(spec.pillar for spec in specs)
        self._typed = (routing_instructions(specs, rules=rules), typed)
        self._transcribing = (
            routing_instructions(specs, rules=rules, transcribing=True),
            transcribed,
        )

    async def route(
        self,
        tracked: frozenset[str],
        *,
        text: str = "",
        media: tuple[MediaBlob, ...] = (),
        briefing: str = "",
    ) -> RoutingOutcome:
        instructions, schema = self._transcribing if media else self._typed
        prompt = Prompt(
            step=PipelineStep.routing,
            instructions=briefed(instructions, briefing),
            instructions_version=version_of(instructions),
            utterance=text,
            media=media,
        )
        completion: Completion[PassOne] = await self._model.complete(
            prompt, schema=schema, tier=ModelTier.fast
        )
        answer = completion.value
        heard = answer.heard(text)
        known = [mention for mention in answer.mentions if mention.pillar in self._known]
        named = frozenset(mention.pillar for mention in known)
        routes = named & tracked if answer.is_health_related else frozenset()
        if not routes:
            return NothingToLog(heard, _why_nothing(answer), (completion.usage,))

        return Routed(
            heard=heard,
            routes=routes,
            untracked=named - routes,
            mentions={
                pillar: tuple(mention.said for mention in known if mention.pillar == pillar)
                for pillar in sorted(routes)
            },
            usage=completion.usage,
        )


def _why_nothing(answer: PassOne) -> NothingToLogReason:
    if answer.states_a_lasting_fact:
        return NothingToLogReason.a_lasting_fact
    if answer.is_health_related:
        return NothingToLogReason.no_enabled_pillar
    return NothingToLogReason.not_a_health_log
