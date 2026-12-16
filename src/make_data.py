"""Generate the synthetic motor insurance claims table.

4,000 rows, seed 42, the columns the brief asks for. The claim cost is built from
a documented rule with noise, so a model has something real to learn and a
baseline has something to lose against.

    python -m src.make_data
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import load_config, resolve

VEHICLE_TYPES = ["sedan", "suv", "van"]
BASE_COST = {"sedan": 9000.0, "suv": 12500.0, "van": 15000.0}


def build(n_rows: int, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    driver_age = rng.integers(18, 81, n_rows)
    vehicle_age = rng.integers(0, 26, n_rows)
    mileage = rng.integers(1000, 60001, n_rows)
    prior_claims = rng.integers(0, 7, n_rows)
    vehicle_type = rng.choice(VEHICLE_TYPES, size=n_rows, p=[0.5, 0.35, 0.15])

    base = np.array([BASE_COST[v] for v in vehicle_type])
    # young drivers and older vehicles cost more; mileage and history add risk
    age_factor = 1.0 + 0.9 * np.exp(-(driver_age - 18) / 6.0)
    vehicle_factor = 1.0 + 0.02 * vehicle_age
    mileage_factor = 1.0 + 0.25 * (mileage / 60000.0)
    history_factor = 1.0 + 0.18 * prior_claims
    noise = rng.gamma(shape=4.0, scale=0.25, size=n_rows)

    cost = base * age_factor * vehicle_factor * mileage_factor * history_factor * noise
    cost = np.clip(cost, 0, None).round(2)

    return pd.DataFrame({
        "driver_age": driver_age,
        "vehicle_age_years": vehicle_age,
        "annual_mileage_km": mileage,
        "prior_claims": prior_claims,
        "vehicle_type": vehicle_type,
        "claim_cost_egp": cost,
    })


def main() -> None:
    cfg = load_config()
    out = resolve(cfg["data"]["raw_path"])
    df = build(int(cfg["data"]["n_rows"]), int(cfg["data"]["seed"]))
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"wrote {out}: {df.shape}")
    print(df.head(3).to_string(index=False))
    print(f"claim_cost_egp: mean {df.claim_cost_egp.mean():,.0f} | "
          f"median {df.claim_cost_egp.median():,.0f} | max {df.claim_cost_egp.max():,.0f}")


if __name__ == "__main__":
    main()
