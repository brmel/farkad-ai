from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field


class PipelineStep(StrEnum):
    """This package's own stages. A consumer labels its own calls with its own StrEnum."""

    routing = "routing"
    extraction = "extraction"
    recompute = "recompute"


class Reasoning(StrEnum):
    none = "none"
    brief = "brief"
    thorough = "thorough"


class ModelTier(StrEnum):
    fast = "fast"
    standard = "standard"


class InputModality(StrEnum):
    text = "text"
    audio = "audio"
    image = "image"


class MediaType(StrEnum):
    audio_aac = "audio/aac"
    image_jpeg = "image/jpeg"
    image_png = "image/png"

    @property
    def modality(self) -> InputModality:
        match self:
            case MediaType.audio_aac:
                return InputModality.audio
            case MediaType.image_jpeg | MediaType.image_png:
                return InputModality.image


@dataclass(frozen=True, slots=True)
class MediaBlob:
    content_type: MediaType
    data: bytes


class Usage(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    step: StrEnum
    model: str
    prompt_version: str
    input_modality: InputModality
    input_tokens: int = Field(ge=0)
    cached_input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    latency_ms: int = Field(ge=0)

    @classmethod
    def answering(
        cls,
        prompt: Prompt,
        *,
        model: str,
        input_tokens: int,
        cached_input_tokens: int,
        output_tokens: int,
        latency_ms: int,
    ) -> Usage:
        return cls(
            step=prompt.step,
            model=model,
            prompt_version=prompt.instructions_version,
            input_modality=prompt.input_modality,
            input_tokens=input_tokens,
            cached_input_tokens=cached_input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
        )


@dataclass(frozen=True, slots=True)
class Prompt:
    step: StrEnum
    instructions: str
    instructions_version: str
    utterance: str = ""
    media: tuple[MediaBlob, ...] = field(default_factory=tuple)

    @property
    def input_modality(self) -> InputModality:
        carried = {blob.content_type.modality for blob in self.media}
        if InputModality.audio in carried:
            return InputModality.audio
        return InputModality.image if carried else InputModality.text


@dataclass(frozen=True, slots=True)
class Completion[T: BaseModel]:
    value: T
    usage: Usage


class Unavailability(StrEnum):
    provider_refused = "provider_refused"
    output_did_not_parse = "output_did_not_parse"
    usage_not_reported = "usage_not_reported"
    timed_out = "timed_out"


class MissingCredentialsError(Exception):
    def __init__(self, provider: str, remedy: str) -> None:
        super().__init__(f"the {provider} provider needs {remedy}")


class ModelUnavailableError(Exception):
    """Carries no prompt and no transcript, which a log would then hold.

    `usages` holds every call that was answered, and so paid for, before this was raised.
    """

    def __init__(
        self,
        tier: ModelTier,
        model: str,
        because: Unavailability,
        detail: str,
        *,
        usages: tuple[Usage, ...] = (),
    ) -> None:
        super().__init__(f"{tier} model {model} unavailable: {because} ({detail})")
        self.model = model
        self.because = because
        self.usages = usages


@dataclass(frozen=True, slots=True)
class ModelChoice:
    model: str
    reasoning: Reasoning = Reasoning.none


class TierChoices(Protocol):
    """Which model a tier runs, asked on every call so it can change without a restart."""

    async def __call__(self, tier: ModelTier) -> ModelChoice: ...


def fixed(choices: Mapping[ModelTier, ModelChoice]) -> TierChoices:
    async def choose(tier: ModelTier) -> ModelChoice:
        return choices[tier]

    return choose


class Model(Protocol):
    async def complete[T: BaseModel](
        self, prompt: Prompt, *, schema: type[T], tier: ModelTier
    ) -> Completion[T]:
        """A fully parsed `schema` instance, never a partial one, or `ModelUnavailableError`."""
        ...
