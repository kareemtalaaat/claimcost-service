"""FastAPI service for the claim cost model.

    uvicorn src.api:app --host 0.0.0.0 --port 8000

The request schema mirrors the data ranges in the brief, so a value the model was
never trained on is rejected with a 422 rather than scored.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

import joblib
import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

from src.config import load_config, resolve

app = FastAPI(
    title="ClaimCost Estimator",
    version="1.0.0",
    description="Estimates the claim cost in EGP for a motor insurance policy.",
)


class ClaimRequest(BaseModel):
    """One policy. Unknown fields are rejected, not ignored."""

    model_config = ConfigDict(extra="forbid")

    driver_age: int = Field(ge=18, le=80, description="age of the main driver")
    vehicle_age_years: int = Field(ge=0, le=25, description="vehicle age in years")
    annual_mileage_km: int = Field(ge=1000, le=60000, description="annual mileage in km")
    prior_claims: int = Field(ge=0, le=6, description="claims in the last three years")
    vehicle_type: Literal["sedan", "suv", "van"]


class ClaimResponse(BaseModel):
    estimated_cost_egp: float = Field(ge=0, description="estimated claim cost, clipped at zero")
    model: str = Field(description="the model that produced the estimate")


@lru_cache(maxsize=1)
def get_model():
    """Load the model once per process."""
    cfg = load_config()
    return joblib.load(resolve(cfg["paths"]["model_path"])), cfg


@app.get("/health")
def health() -> dict:
    model, _ = get_model()
    return {"status": "ok", "model_loaded": model is not None}


@app.post("/predict", response_model=ClaimResponse)
def predict(request: ClaimRequest) -> ClaimResponse:
    model, _ = get_model()
    frame = pd.DataFrame([request.model_dump()])
    raw = float(model.predict(frame)[0])
    return ClaimResponse(estimated_cost_egp=max(0.0, round(raw, 2)),
                         model=type(model.named_steps["model"]).__name__)
