from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from farkad_ai.models.port import Usage


class PillarSpec(Protocol):
    @property
    def pillar(self) -> str: ...

    @property
    def intent(self) -> str: ...


class NothingToLogReason(StrEnum):
    not_a_health_log = "not_a_health_log"
    no_enabled_pillar = "no_enabled_pillar"
    a_lasting_fact = "a_lasting_fact"


@dataclass(frozen=True, slots=True)
class Heard:
    transcript: str
    language: str
    states_a_lasting_fact: bool
    headline: Mapping[str, str]


@dataclass(frozen=True, slots=True)
class Routed:
    heard: Heard
    routes: frozenset[str]
    untracked: frozenset[str]
    mentions: Mapping[str, tuple[str, ...]]
    usage: Usage


@dataclass(frozen=True, slots=True)
class NothingToLog:
    heard: Heard
    reason: NothingToLogReason
    usages: tuple[Usage, ...]


RoutingOutcome = Routed | NothingToLog
