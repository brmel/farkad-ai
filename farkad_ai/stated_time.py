from __future__ import annotations

from dataclasses import dataclass
from datetime import time
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator

from farkad_ai.prompts import schema_words

_WORDS = schema_words("extraction")


class PartOfDay(StrEnum):
    morning = "morning"
    midday = "midday"
    afternoon = "afternoon"
    evening = "evening"
    night = "night"


@dataclass(frozen=True, slots=True)
class StatedTime:
    day_offset: int
    time_of_day: time | PartOfDay | None

    @property
    def names_a_day(self) -> bool:
        return self.day_offset != 0


class TimeHint(BaseModel):
    __doc__ = _WORDS["TimeHint"]
    model_config = ConfigDict(extra="forbid")

    day_offset: int = Field(description=_WORDS["TimeHint.day_offset"])
    clock: time | None = Field(default=None, description=_WORDS["TimeHint.clock"])
    part_of_day: PartOfDay | None = Field(default=None, description=_WORDS["TimeHint.part_of_day"])

    @field_validator("clock")
    @classmethod
    def _drop_offset(cls, clock: time | None) -> time | None:
        """Gemini answers "at eleven" with `23:00:00Z`, and the Z is formatting, not a zone."""
        return clock.replace(tzinfo=None) if clock else clock

    def stated(self) -> StatedTime | None:
        time_of_day = self.clock if self.clock is not None else self.part_of_day
        if self.day_offset == 0 and time_of_day is None:
            return None
        return StatedTime(day_offset=self.day_offset, time_of_day=time_of_day)
