"""Tests for the saved model and the recorded metrics."""

import json
import pathlib

import joblib
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODEL = ROOT / "reports" / "model.joblib"
METRICS = ROOT / "reports" / "metrics.json"

ONE_CLAIM = {
    "driver_age": 35, "vehicle_age_years": 4, "annual_mileage_km": 20000,
    "prior_claims": 1, "vehicle_type": "sedan",
}


def test_model_file_exists_and_loads():
    """The trained model is committed and can be loaded."""
    assert MODEL.is_file()
    model = joblib.load(MODEL)
    assert hasattr(model, "predict")


def test_prediction_is_a_positive_number():
    """A single claim produces one finite, positive cost."""
    model = joblib.load(MODEL)
    out = model.predict(pd.DataFrame([ONE_CLAIM]))
    assert len(out) == 1
    assert np.isfinite(out[0])
    assert out[0] > 0


def test_metrics_beat_the_baseline():
    """The recorded model beats the mean baseline on the test set."""
    metrics = json.loads(METRICS.read_text())
    assert metrics["test"]["mae_egp"] < metrics["test_baseline_mae_egp"]
    assert metrics["improvement_pct_over_baseline"] > 0
