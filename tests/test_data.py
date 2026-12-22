"""Tests for the synthetic claims generator: schema, determinism and sane values."""

import pandas as pd

from src.make_data import build

COLUMNS = ["driver_age", "vehicle_age_years", "annual_mileage_km",
           "prior_claims", "vehicle_type", "claim_cost_egp"]


def test_columns_and_shape():
    """The table has the six columns the brief names, in the same order."""
    table = build(200, seed=42)
    assert list(table.columns) == COLUMNS
    assert len(table) == 200


def test_same_seed_same_table():
    """The generator is deterministic, so a rerun reproduces the dataset."""
    first = build(50, seed=42)
    second = build(50, seed=42)
    pd.testing.assert_frame_equal(first, second)


def test_different_seed_different_table():
    """A different seed produces different rows."""
    assert not build(50, seed=42).equals(build(50, seed=7))


def test_claim_cost_is_never_negative():
    """A claim cost is money owed, so it cannot be below zero."""
    assert (build(500, seed=42)["claim_cost_egp"] >= 0).all()


def test_values_are_in_range():
    """Age, vehicle age, mileage and prior claims stay inside the documented bounds."""
    table = build(500, seed=42)
    assert table["driver_age"].between(18, 80).all()
    assert table["vehicle_age_years"].between(0, 25).all()
    assert table["annual_mileage_km"].between(1000, 60000).all()
    assert table["prior_claims"].between(0, 6).all()
    assert set(table["vehicle_type"]).issubset({"sedan", "suv", "van"})
