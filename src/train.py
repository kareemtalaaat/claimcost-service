"""Train, compare, choose, evaluate once, save, and log the run to MLflow.

    python -m src.train

The simplicity rule in config.toml was written before the results were seen:
among the models whose mean cross-validated MAE is within tolerance_pct of the
best, keep the simplest one, where dummy < ridge < gradient_boosting.
"""

from __future__ import annotations

import json
import time

import joblib
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.config import load_config, resolve

TARGET = "claim_cost_egp"
NUMERIC = ["driver_age", "vehicle_age_years", "annual_mileage_km", "prior_claims"]
CATEGORICAL = ["vehicle_type"]
SIMPLICITY_ORDER = ["dummy_mean", "ridge", "gradient_boosting"]


def preprocessor() -> ColumnTransformer:
    return ColumnTransformer([
        ("num", StandardScaler(), NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
    ])


def candidates(cfg: dict) -> dict[str, Pipeline]:
    gb = cfg["models"]["gradient_boosting"]
    return {
        "dummy_mean": Pipeline([("prep", preprocessor()),
                                ("model", DummyRegressor(strategy="mean"))]),
        "ridge": Pipeline([("prep", preprocessor()),
                           ("model", Ridge(alpha=float(cfg["models"]["ridge"]["alpha"])))]),
        "gradient_boosting": Pipeline([
            ("prep", preprocessor()),
            ("model", HistGradientBoostingRegressor(
                max_depth=int(gb["max_depth"]),
                learning_rate=float(gb["learning_rate"]),
                max_iter=int(gb["max_iter"]),
                l2_regularization=float(gb["l2_regularization"]),
                random_state=int(cfg["split"]["random_state"]),
            )),
        ]),
    }


def main() -> None:
    cfg = load_config()
    df = pd.read_csv(resolve(cfg["data"]["raw_path"]))
    print(f"loaded {len(df)} rows from {cfg['data']['raw_path']}")

    # split first: nothing below sees the test rows until the single evaluation
    train, test = train_test_split(
        df, test_size=float(cfg["split"]["test_size"]),
        random_state=int(cfg["split"]["random_state"]),
    )
    print(f"train {len(train)} | test {len(test)}")

    cv = KFold(n_splits=int(cfg["cv"]["n_splits"]), shuffle=True,
               random_state=int(cfg["split"]["random_state"]))
    X_train, y_train = train[NUMERIC + CATEGORICAL], train[TARGET]

    mlflow.set_tracking_uri(cfg["paths"]["mlflow_tracking_uri"])
    mlflow.set_registry_uri(cfg["paths"]["mlflow_tracking_uri"])
    mlflow.set_experiment("claimcost")

    cv_results = {}
    for name, pipe in candidates(cfg).items():
        scores = -cross_val_score(pipe, X_train, y_train, cv=cv,
                                  scoring="neg_mean_absolute_error", n_jobs=1)
        cv_results[name] = {
            "cv_mae_mean": float(scores.mean()),
            "cv_mae_std": float(scores.std()),
            "folds": [float(s) for s in scores],
        }
        print(f"{name:18s} CV MAE {scores.mean():,.0f} +/- {scores.std():,.0f} EGP")
        # one MLflow run per candidate, with cross-validated metrics only:
        # the test set is not touched until the model is chosen
        with mlflow.start_run(run_name=f"candidate-{name}"):
            mlflow.set_tag("model_type", name)
            mlflow.set_tag("stage", "candidate_cv")
            mlflow.log_params({
                "test_size": cfg["split"]["test_size"],
                "random_state": cfg["split"]["random_state"],
                "cv_folds": cfg["cv"]["n_splits"],
                "model": name,
            })
            mlflow.log_metrics({"cv_mae_egp": float(scores.mean()),
                                "cv_mae_std_egp": float(scores.std())})

    best_name = min(cv_results, key=lambda n: cv_results[n]["cv_mae_mean"])
    best_mae = cv_results[best_name]["cv_mae_mean"]
    tolerance = float(cfg["selection"]["tolerance_pct"])
    within = [n for n in SIMPLICITY_ORDER
              if cv_results[n]["cv_mae_mean"] <= best_mae * (1 + tolerance / 100)]
    chosen = min(within, key=SIMPLICITY_ORDER.index)
    print(f"best CV MAE: {best_name} at {best_mae:,.0f} EGP")
    print(f"within {tolerance}%: {within} -> chosen by the simplicity rule: {chosen}")

    model = candidates(cfg)[chosen].fit(X_train, y_train)

    # the test set, once
    X_test, y_test = test[NUMERIC + CATEGORICAL], test[TARGET]
    predictions = model.predict(X_test)
    test_metrics = {
        "mae_egp": float(mean_absolute_error(y_test, predictions)),
        "rmse_egp": float(np.sqrt(mean_squared_error(y_test, predictions))),
        "r2": float(r2_score(y_test, predictions)),
        "n_test": int(len(y_test)),
    }
    baseline_mae = float(mean_absolute_error(
        y_test, candidates(cfg)["dummy_mean"].fit(X_train, y_train).predict(X_test)))
    print(f"test MAE {test_metrics['mae_egp']:,.0f} EGP | baseline {baseline_mae:,.0f} EGP | "
          f"R2 {test_metrics['r2']:.3f}")

    metrics = {
        "chosen_model": chosen,
        "simplicity_rule": {
            "tolerance_pct": tolerance,
            "order": SIMPLICITY_ORDER,
            "best_cv_model": best_name,
            "models_within_tolerance": within,
        },
        "cv": cv_results,
        "test": test_metrics,
        "test_baseline_mae_egp": baseline_mae,
        "improvement_pct_over_baseline": 100 * (baseline_mae - test_metrics["mae_egp"]) / baseline_mae,
        "n_train": int(len(train)),
        "n_test": int(len(test)),
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    metrics_path = resolve(cfg["paths"]["metrics_path"])
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics, indent=2) + "\n")
    joblib.dump(model, resolve(cfg["paths"]["model_path"]))
    print(f"metrics -> {metrics_path} | model -> {cfg['paths']['model_path']}")

    mlflow.set_tracking_uri(cfg["paths"]["mlflow_tracking_uri"])
    mlflow.set_registry_uri(cfg["paths"]["mlflow_tracking_uri"])
    mlflow.set_experiment("claimcost")
    with mlflow.start_run(run_name=f"final-{chosen}"):
        mlflow.set_tag("model_type", chosen)
        mlflow.set_tag("stage", "final")
        mlflow.log_params({
            "test_size": cfg["split"]["test_size"],
            "random_state": cfg["split"]["random_state"],
            "cv_folds": cfg["cv"]["n_splits"],
            "tolerance_pct": tolerance,
            "chosen_model": chosen,
        })
        mlflow.log_param("ridge_alpha", cfg["models"]["ridge"]["alpha"])
        mlflow.log_param("gb_max_depth", cfg["models"]["gradient_boosting"]["max_depth"])
        mlflow.log_param("gb_learning_rate", cfg["models"]["gradient_boosting"]["learning_rate"])
        mlflow.log_param("gb_max_iter", cfg["models"]["gradient_boosting"]["max_iter"])
        for name, result in cv_results.items():
            mlflow.log_metric(f"cv_mae_{name}", result["cv_mae_mean"])
            mlflow.log_metric(f"cv_mae_std_{name}", result["cv_mae_std"])
        mlflow.log_metrics({
            "test_mae_egp": test_metrics["mae_egp"],
            "test_rmse_egp": test_metrics["rmse_egp"],
            "test_r2": test_metrics["r2"],
            "test_baseline_mae_egp": baseline_mae,
        })
        mlflow.log_artifact(str(metrics_path), artifact_path="reports")
        mlflow.sklearn.log_model(model, name="model")
        run_id = mlflow.active_run().info.run_id
    print(f"mlflow run logged: {run_id}")


if __name__ == "__main__":
    main()
