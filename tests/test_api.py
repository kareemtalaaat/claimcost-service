"""API tests: the happy path and every way the schema should say no."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.api import app

client = TestClient(app)

VALID = {
    "driver_age": 35,
    "vehicle_age_years": 4,
    "annual_mileage_km": 15000,
    "prior_claims": 1,
    "vehicle_type": "suv",
}


def test_health_reports_the_model_is_loaded():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "model_loaded": True}


def test_predict_returns_a_positive_cost():
    response = client.post("/predict", json=VALID)
    assert response.status_code == 200
    body = response.json()
    assert body["estimated_cost_egp"] > 0
    assert body["model"] == "Ridge"


@pytest.mark.parametrize(
    "payload",
    [
        {**VALID, "vehicle_type": "truck"},                                      
        {**VALID, "driver_age": 15},                                       
        {**VALID, "annual_mileage_km": 90000},                             
        {**VALID, "prior_claims": -1},                           
        {**VALID, "colour": "red"},                                          
        {k: v for k, v in VALID.items() if k != "driver_age"},                 
    ],
)
def test_invalid_requests_are_rejected(payload):
    response = client.post("/predict", json=payload)
    assert response.status_code == 422, response.text


def test_cost_is_never_negative():
    """A very cheap policy still returns zero rather than a negative cost."""
    payload = {**VALID, "driver_age": 45, "vehicle_age_years": 0,
               "annual_mileage_km": 1000, "prior_claims": 0, "vehicle_type": "sedan"}
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    assert response.json()["estimated_cost_egp"] >= 0
