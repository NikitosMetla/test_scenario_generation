from __future__ import annotations

from dataclasses import dataclass

import pytest

IMBALANCE_THRESHOLD_PCT = 1.5
CONFIRMATION_TIME_S = 60
HYSTERESIS_PCT = 0.3
PRESSURE_DROP_ALARM_MPA_MIN = 0.2


@dataclass
class Reading:
    qin: float
    qout: float
    pin: float
    pressure_drop_rate: float = 0.0
    held_for_s: int = 0


def imbalance_pct(reading: Reading) -> float:
    return (reading.qin - reading.qout) / reading.qin * 100.0


def evaluate(reading: Reading) -> str:
    delta = imbalance_pct(reading)
    if delta >= 2.0 or reading.pressure_drop_rate > PRESSURE_DROP_ALARM_MPA_MIN:
        return "alarm"
    if delta >= IMBALANCE_THRESHOLD_PCT and reading.held_for_s >= CONFIRMATION_TIME_S:
        return "warning"
    return "none"


def test_nominal_regime_emits_no_signal() -> None:
    reading = Reading(qin=1000.0, qout=994.0, pin=5.6)
    assert imbalance_pct(reading) == pytest.approx(0.6, abs=0.05)
    assert evaluate(reading) == "none"


def test_boundary_regime_requires_confirmation_time() -> None:
    not_yet = Reading(qin=1000.0, qout=984.0, pin=5.0, held_for_s=40)
    assert evaluate(not_yet) == "none"

    confirmed = Reading(qin=1000.0, qout=984.0, pin=5.0, held_for_s=60)
    assert evaluate(confirmed) == "warning"


def test_boundary_regime_clears_with_hysteresis() -> None:
    cleared = Reading(qin=1000.0, qout=989.0, pin=5.0, held_for_s=120)
    assert imbalance_pct(cleared) < IMBALANCE_THRESHOLD_PCT - HYSTERESIS_PCT
    assert evaluate(cleared) == "none"


def test_emergency_regime_alarms_immediately_on_pressure_drop() -> None:
    reading = Reading(qin=1000.0, qout=976.0, pin=5.4, pressure_drop_rate=0.3)
    assert imbalance_pct(reading) == pytest.approx(2.4, abs=0.05)
    assert evaluate(reading) == "alarm"
