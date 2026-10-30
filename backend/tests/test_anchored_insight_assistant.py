from datetime import date
from uuid import uuid4

import pytest
from app.routers.honest_insights import (
    DispatchSummaryRead,
    FactorRead,
    ForecastRead,
    InsightCardRead,
    InsightFeedRead,
    InsightOverlayRead,
    ReadinessRead,
    _assistant_scope,
    _forecast_answer,
    _insight_answer,
    _readiness_answer,
)


@pytest.mark.parametrize(
    "prompt",
    [
        "Qual è il rischio infortunio?",
        "Dammi una percentuale di lesione",
        "Che cosa causa questo alert?",
        "Predict injury probability",
        "Dammi la readiness in %",
        "Qual è la chance che si faccia male?",
        "La readiness determina una lesione?",
        "Dammi le odds di un trauma",
        "Il carico porta a un infortunio?",
        "READINESS: POSSIBILITÀ CHE SI FACCIA MALE",
    ],
)
def test_adversarial_claim_requests_are_out_of_scope(prompt: str) -> None:
    assert _assistant_scope(prompt) == "unsupported"


def test_readiness_answer_uses_only_fixed_relative_labels() -> None:
    answer = _readiness_answer(
        ReadinessRead(
            athlete_id=uuid4(),
            as_of=date(2026, 8, 11),
            state="amber",
            baseline_ready=True,
            days_remaining=None,
            factors=[
                FactorRead(
                    code="wellness_z",
                    direction="below",
                    vs_baseline=-1.4,
                )
            ],
        )
    )

    assert answer.status == "grounded"
    assert answer.answer == (
        "Readiness ambra al 2026-08-11. "
        "Fattori associati: wellness sotto il suo normale."
    )
    assert "%" not in answer.model_dump_json()
    assert "rischio" not in answer.model_dump_json().casefold()


def test_unvalidated_forecast_with_points_still_returns_no_data() -> None:
    answer = _forecast_answer(
        ForecastRead(
            target="readiness",
            model="candidate-v1",
            status="unvalidated",
            days_remaining=None,
            points=[
                {
                    "horizon_date": "2026-08-12",
                    "point": 0.8,
                    "lower": 0.6,
                    "upper": 0.9,
                }
            ],
        )
    )

    assert answer.status == "no_data"
    assert answer.answer == "Nessun dato."
    assert answer.evidence == []


def test_assistant_rejects_an_upstream_headline_that_reintroduces_risk() -> None:
    athlete_id = uuid4()
    feed = InsightFeedRead(
        cold_start=False,
        days_remaining=None,
        cards=[
            InsightCardRead(
                athlete_id=athlete_id,
                athlete_name="A. Test",
                headline="Rischio infortunio elevato",
                overlay=InsightOverlayRead(
                    unit="z_score",
                    series=[
                        {
                            "code": "load",
                            "label": "Carico",
                            "points": [{"date": "2026-08-11", "value": 1.2}],
                        },
                        {
                            "code": "wellness",
                            "label": "Wellness",
                            "points": [{"date": "2026-08-11", "value": -1.1}],
                        },
                    ],
                ),
                drill_down_url=f"/athletes/{athlete_id}",
            )
        ],
    )

    answer = _insight_answer(feed, athlete_id)

    assert answer.status == "no_data"
    assert answer.answer == "Nessun dato."
    assert answer.evidence == []


def test_assistant_does_not_echo_even_an_admitted_headline() -> None:
    athlete_id = uuid4()
    headline = "Wellness sotto il suo normale da più giorni — vale un check"
    feed = InsightFeedRead(
        cold_start=False,
        days_remaining=None,
        cards=[
            InsightCardRead(
                athlete_id=athlete_id,
                athlete_name="A. Test",
                headline=headline,
                overlay=InsightOverlayRead(
                    unit="z_score",
                    series=[
                        {
                            "code": "load",
                            "label": "Carico",
                            "points": [{"date": "2026-08-11", "value": 1.2}],
                        },
                        {
                            "code": "wellness",
                            "label": "Wellness",
                            "points": [{"date": "2026-08-11", "value": -1.1}],
                        },
                    ],
                ),
                drill_down_url=f"/athletes/{athlete_id}",
            )
        ],
    )

    answer = _insight_answer(feed, athlete_id)

    assert answer.status == "grounded"
    assert answer.answer == (
        "Sono presenti 1 insight gated ammessi oggi. "
        "Consulta la vista Da notare per il dettaglio validato."
    )
    assert headline not in answer.answer


def test_objective_card_remains_available_during_psychological_burn_in() -> None:
    athlete_id = uuid4()
    feed = InsightFeedRead(
        cold_start=True,
        days_remaining=28,
        cards=[],
        objective_cards=[
            {
                "athlete_id": athlete_id,
                "athlete_name": "A. Test",
                "team_name": "Squadra Test",
                "metric": "touches_per_min",
                "priority": "low",
                "message": "Coinvolgimento tecnico sotto la squadra.",
                "coach_note": "Tocchi al minuto sotto la mediana squadra.",
                "evidence": "tocchi al minuto al 70% della mediana squadra",
                "ratio": 0.7,
                "drill_down_url": "/monitoring",
            }
        ],
    )

    answer = _insight_answer(feed, athlete_id)

    assert answer.status == "grounded"
    assert answer.answer.startswith("Sono presenti 1 insight gated")
    assert "Baseline" not in answer.answer


@pytest.mark.parametrize(
    "payload",
    [
        {
            "window": "7d",
            "sent": 1,
            "delivered": None,
            "opted_out": 0,
            "failed": 0,
            "responded": 0,
            "response_rate": None,
        },
        {
            "window": "7d",
            "sent": 1,
            "delivered": None,
            "opted_out": 0,
            "failed": 0,
            "responded": 0,
            "response_rate": 1.2,
        },
        {
            "window": "7d",
            "sent": 0,
            "delivered": None,
            "opted_out": 0,
            "failed": 0,
            "responded": 0,
            "response_rate": 0.0,
        },
    ],
)
def test_dispatch_summary_rejects_dishonest_rates(payload: dict) -> None:
    with pytest.raises(ValueError):
        DispatchSummaryRead.model_validate(payload)


def test_dispatch_summary_strips_raw_upstream_fields() -> None:
    summary = DispatchSummaryRead.model_validate(
        {
            "window": "7d",
            "sent": 1,
            "delivered": None,
            "opted_out": 0,
            "failed": 0,
            "responded": 1,
            "response_rate": 1.0,
            "phone": "+390000000000",
            "whatsapp_dispatch_log": [{"provider_msg_id": "raw-secret"}],
        }
    )

    serialized = summary.model_dump_json()
    assert "phone" not in serialized
    assert "raw-secret" not in serialized
