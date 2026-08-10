"""Uniform, server-computed individual baseline contract."""

from __future__ import annotations

from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, model_validator


class MetricVsBaseline(BaseModel):
    code: str
    current: float | None
    baseline_mean: float | None
    baseline_sd: float | None
    z: float | None
    vs_normal: Literal["below", "within", "above"] | None
    baseline_ready: bool

    @model_validator(mode="after")
    def validate_honest_state(self) -> MetricVsBaseline:
        if self.current is None and (self.z is not None or self.vs_normal is not None):
            raise ValueError("missing current value cannot have a relative state")
        if not self.baseline_ready and (self.z is not None or self.vs_normal is not None):
            raise ValueError("an immature baseline cannot have a relative state")
        if (
            self.baseline_ready
            and self.current is not None
            and self.z is None
            and self.vs_normal != "within"
        ):
            raise ValueError("a mature non-computable z-score must be within normal")
        return self


class AthleteBaselineMetrics(BaseModel):
    athlete_id: UUID
    as_of: date
    metrics: list[MetricVsBaseline]
